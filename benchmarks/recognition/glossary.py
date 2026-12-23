"""Does a glossary help? Replays reviewed sessions and prints totals without any text.

Compares plain GigaAM v4 with two uses of a glossary: correcting the text afterwards
with the current test build's rules, and giving the engine the words in advance.
"""

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

import scoring
from engines import RATE, load_audio, read_json, write_json

STRENGTHS = (0.25, 0.5, 1.0, 1.5)
MAIN_STRENGTH = 0.5  # Chosen before the first run, so the main result is not tuned on the test data.
BEAM = 8
PER_FRAME = 3


def key(text: str) -> str:
    """Compare as the glossary is written: without the difference between ё and е."""
    return scoring.normalize(text).replace("ё", "е")


def read_terms(path: Path) -> list[str]:
    """Read every list of the test build's glossaries.json. The file is never changed."""
    lists = json.loads(path.read_text(encoding="utf-8"))["lists"].values()
    return [term for entry in lists for term in entry["terms"] if key(term)]


class Hints:
    """Rewards text whose words begin like glossary words, and takes the reward back otherwise."""

    START = (0, True, 0.0)  # (position in the word tree, still matching, reward not yet earned)

    def __init__(self, words: set[str], strength: float) -> None:
        self.strength = strength
        self.tree: list[dict[str, int]] = [{}]
        self.ends: set[int] = set()
        for word in words:
            node = 0
            for letter in word:
                if letter not in self.tree[node]:
                    self.tree[node][letter] = len(self.tree)
                    self.tree.append({})
                node = self.tree[node][letter]
            self.ends.add(node)

    def add(self, state: tuple, text: str) -> tuple[tuple, float]:
        """Return the new state and the change in score."""
        node, matching, pending = state
        change = 0.0
        for letter in text.lower().replace("ё", "е"):
            if not letter.isalnum():
                change += self.finish((node, matching, pending))
                node, matching, pending = self.START
            elif matching and letter in self.tree[node]:
                node = self.tree[node][letter]
                pending += self.strength
                change += self.strength
            else:
                change -= pending
                matching, pending = False, 0.0
        return (node, matching, pending), change

    def reward(self, text: str) -> float:
        """Return what this text earned from hints in total."""
        state, change = self.add(self.START, text)
        return change + self.finish(state)

    def finish(self, state: tuple) -> float:
        node, matching, pending = state
        return 0.0 if matching and node in self.ends else -pending


@dataclass
class Guess:
    tokens: tuple[int, ...]
    score: float
    hint: tuple
    memory: list = field(repr=False)  # Decoder state, plus its output once computed.


def log_softmax(values: np.ndarray) -> np.ndarray:
    values = values - values.max(axis=-1, keepdims=True)
    return values - np.log(np.exp(values).sum(axis=-1, keepdims=True))


class Decoder:
    """Beam search over GigaAM v4, which onnx-asr does not provide."""

    def __init__(self, model) -> None:
        asr = model.asr
        self.asr, self.blank = asr, asr._blank_idx
        self.pieces = [asr._vocab[i].replace("▁", " ") for i in range(self.blank)]

    def encode(self, samples: np.ndarray) -> np.ndarray:
        features = self.asr._preprocessor(samples[None], np.array([len(samples)], dtype=np.int64))
        encoded, lengths = self.asr._encode(*features)
        return encoded[0, : lengths[0]]

    def _next(self, guesses: list[Guess], frame: np.ndarray) -> np.ndarray:
        waiting = [guess for guess in guesses if len(guess.memory) == 2]
        if waiting:
            last = [[guess.tokens[-1] if guess.tokens else self.blank] for guess in waiting]
            h, c = (np.concatenate([guess.memory[i] for guess in waiting], axis=1) for i in (0, 1))
            output, h, c = self.asr._decoder.run(
                ["dec", "h", "c"], {"x": np.array(last, dtype=np.int64), "h.1": h, "c.1": c}
            )
            for i, guess in enumerate(waiting):
                guess.memory[:] = [h[:, i : i + 1], c[:, i : i + 1], output[i : i + 1]]
        decoded = np.concatenate([guess.memory[2] for guess in guesses]).transpose(0, 2, 1)
        encoded = np.repeat(frame[None, :, None], len(guesses), axis=0)
        (joint,) = self.asr._joiner.run(["joint"], {"enc": encoded, "dec": decoded})
        return log_softmax(joint.reshape(len(guesses), -1).astype(np.float64))

    def search(self, encoded: np.ndarray, hints: Hints) -> list[str]:
        """Return the best distinct texts, best first."""
        return [text for text, _ in self.ranked(encoded, hints)]

    def ranked(self, encoded: np.ndarray, hints: Hints) -> list[tuple[str, float]]:
        """Return the best distinct texts with their scores, best first."""
        zeros = [np.zeros((1, 1, self.asr.PRED_HIDDEN), dtype=np.float32) for _ in range(2)]
        guesses = [Guess((), 0.0, Hints.START, zeros)]
        for frame in encoded:
            done: dict[tuple[int, ...], Guess] = {}
            active = guesses
            for step in range(PER_FRAME + 1):
                scores = self._next(active, frame)
                for guess, row in zip(active, scores, strict=True):
                    total = guess.score + row[self.blank]
                    if same := done.get(guess.tokens):
                        same.score = float(np.logaddexp(same.score, total))
                    else:
                        done[guess.tokens] = Guess(guess.tokens, total, guess.hint, guess.memory)
                if step == PER_FRAME:
                    break
                longer = []
                for guess, row in zip(active, scores, strict=True):
                    # Look beyond the beam so that a hint can lift a less likely piece.
                    for token in np.argpartition(row[: self.blank], -4 * BEAM)[-4 * BEAM :]:
                        hint, change = hints.add(guess.hint, self.pieces[token])
                        tokens = (*guess.tokens, int(token))
                        longer.append(Guess(tokens, guess.score + row[token] + change, hint, guess.memory[:2]))
                limit = sorted((g.score for g in done.values()), reverse=True)[:BEAM]
                worst = limit[-1] if len(limit) == BEAM else -np.inf
                active = sorted((g for g in longer if g.score > worst), key=lambda g: -g.score)[:BEAM]
                if not active:
                    break
            guesses = sorted(done.values(), key=lambda g: -g.score)[:BEAM]
        ranked = sorted(guesses, key=lambda g: -(g.score + hints.finish(g.hint)))
        best: dict[str, float] = {}
        for guess in ranked:
            text = key("".join(self.pieces[token] for token in guess.tokens).strip())
            best.setdefault(text, float(guess.score + hints.finish(guess.hint)))
        return list(best.items())


def current_rules(terms: list[str]):
    """Load the test build's correction. Its own copy of the glossary stays empty (S1), so fill it here."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from geneograph_voix.Models import GlossaryCorrection

    GlossaryCorrection.GLOSSARIES["all"] = terms

    def correct(text: str, strictness: int) -> str:
        GlossaryCorrection.GLOSSARY_STRICTNESS = strictness
        return GlossaryCorrection.correct_text_for_column(text, "all")

    return correct


def count(rows: list[dict], variant: str) -> dict:
    """Totals only. A row holds accepted and shown texts, whether the glossary covers it, and outputs."""
    totals = {}
    for group, chosen in (("covered", True), ("not_covered", False)):
        part = [row for row in rows if row["covered"] is chosen]
        plain = [row["outputs"]["plain"][0] in row["accepted"] for row in part]
        right = [row["outputs"][variant][0] in row["accepted"] for row in part]
        totals[group] = {
            "total": len(part),
            "right": sum(right),
            "fixed": sum(now and not before for now, before in zip(right, plain, strict=True)),
            "broken": sum(before and not now for now, before in zip(right, plain, strict=True)),
            "in_top_3": sum(bool(set(row["outputs"][variant][:3]) & row["accepted"]) for row in part),
            # Texts the founder never saw in the review could turn out to be acceptable.
            "never_reviewed": sum(row["outputs"][variant][0] not in row["accepted"] | row["shown"] for row in part),
        }
    return totals


def reviewed_fields(data: Path):
    """Yield (session, phrase id, audio clip, accepted texts) for each scored field, oldest first."""
    for session in sorted((data / "sessions").iterdir()):
        reviews = read_json(session / "review.json", {})
        if not reviews:
            continue
        audio = load_audio(session / "audio.wav")
        for phrase in read_json(session / "phrases.json")["phrases"]:
            review = reviews.get(str(phrase["id"]))
            if review and phrase["found"] and review["status"] == "field" and scoring.accepted_texts(review):
                clip = audio[int(phrase["start"] * RATE) : int(phrase["end"] * RATE)]
                yield session, phrase["id"], clip, [key(text) for text in sorted(scoring.accepted_texts(review))]


def learning(data: Path, words: set[str], decoder: Decoder) -> dict:
    """Replay the fields in order. Each finished field teaches its words to the fields after it."""
    learned: set[str] = set()  # From confirmed cell values.
    unchecked: set[str] = set()  # From whatever the engine wrote, right or wrong.
    rows = []
    for _, _, clip, accepted in reviewed_fields(data):
        encoded = decoder.encode(clip)
        glossaries = {
            "plain": set(),
            "custom": words,
            "learned": learned,
            "custom + learned": words | learned,
            "learned unchecked": unchecked,
        }
        outputs = {
            name: decoder.search(encoded, Hints(known, MAIN_STRENGTH)) or [""] for name, known in glossaries.items()
        }
        seen = any(set(text.split()) <= learned for text in accepted)
        rows.append({"accepted": set(accepted), "shown": set(), "covered": seen, "outputs": outputs})
        learned = learned | set(accepted[0].split())
        unchecked = unchecked | set(outputs["learned unchecked"][0].split())
    return {
        "learned_words": len(learned),
        "learned_words_missing_from_custom": len(learned - words),
        "variants": {name: count(rows, name) for name in rows[0]["outputs"]},
    }


def marking(data: Path, words: set[str], decoder: Decoder) -> dict:
    """How well do simple rules point at wrong fields? Lower values mean less certain."""
    hints = Hints(words, MAIN_STRENGTH)
    rows = []
    for session, _, clip, accepted in reviewed_fields(data):
        encoded = decoder.encode(clip)
        guesses = decoder.ranked(encoded, hints) or [("", 0.0)]
        heard = [(text, score - hints.reward(text)) for text, score in guesses]
        first = guesses[0][0]
        others = [score for text, score in heard if text != first]
        rows.append(
            {
                "session": session.name,
                "right": first in accepted,
                "lead with hints": guesses[0][1] - guesses[1][1] if len(guesses) > 1 else 99.0,
                "lead without hints": heard[0][1] - max(others) if others else 99.0,
                "all words in glossary": 1.0 if set(first.split()) <= words else 0.0,
                "same without glossary": float(first == (decoder.search(encoded, Hints(set(), 0)) or [""])[0]),
            }
        )
    wrong = [row for row in rows if not row["right"]]
    right = [row for row in rows if row["right"]]
    report = {"fields": len(rows), "wrong": len(wrong), "rules": {}, "chance_wrong_ranks_lower": {}}
    for name in ("lead with hints", "lead without hints"):
        pairs = [(w[name] < g[name]) + 0.5 * (w[name] == g[name]) for w in wrong for g in right]
        report["chance_wrong_ranks_lower"][name] = round(sum(pairs) / len(pairs), 3)
        for limit in (0.5, 1, 1.5, 2, 3, 4):
            report["rules"][f"{name} < {limit}"] = tally(rows, lambda row, n=name, x=limit: row[n] < x)
        # Choose the limit on the other sessions, so no session is judged by a limit fitted to it.
        marked = []
        for held in {row["session"] for row in rows}:
            known = [row[name] for row in wrong if row["session"] != held]
            limit = float(np.quantile(known, 0.9)) if known else 0.0
            marked += [row for row in rows if row["session"] == held and row[name] <= limit]
        report["rules"][f"{name}, limit from other sessions"] = tally(rows, lambda row, m=marked: any(row is x for x in m))
    for name in ("all words in glossary", "same without glossary"):
        report["rules"][f"not {name}"] = tally(rows, lambda row, n=name: not row[n])
    for limit in (2, 3, 4):
        report["rules"][f"unknown word and lead with hints < {limit}"] = tally(
            rows, lambda row, x=limit: not row["all words in glossary"] and row["lead with hints"] < x
        )
    return report


def tally(rows: list[dict], marks) -> dict:
    marked = [row for row in rows if marks(row)]
    return {"marked": len(marked), "wrong_caught": sum(not row["right"] for row in marked)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--glossary", type=Path, required=True, help="glossaries.json of the test build")
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--learning", action="store_true", help="test a glossary that learns from finished fields")
    parser.add_argument("--marking", action="store_true", help="test rules for marking uncertain fields")
    arguments = parser.parse_args()

    from engines import load_gigaam

    terms = read_terms(arguments.glossary)
    words = {word for term in terms for word in key(term).split()}
    correct = current_rules(terms)
    engine = "v4-gpu" if arguments.gpu else "v4-cpu"
    model = load_gigaam(engine, arguments.data / "models")
    decoder = Decoder(model)
    if arguments.marking:
        report = marking(arguments.data, words, decoder)
        write_json(arguments.data / f"glossary-marking-{engine}.json", report)
        print(report["fields"], "fields,", report["wrong"], "wrong;", report["chance_wrong_ranks_lower"])
        for name, result in report["rules"].items():
            print(f"{name:46}", result)
        return
    if arguments.learning:
        report = learning(arguments.data, words, decoder)
        write_json(arguments.data / f"glossary-learning-{engine}.json", report)
        print(report["learned_words"], "words learned,", report["learned_words_missing_from_custom"], "of them new")
        for name, groups in report["variants"].items():
            print(f"{name:18}", f"seen before: {groups['covered']}", f"first time: {groups['not_covered']}", sep="  ")
        return
    rows, times = [], {"plain": [], **{f"hints {s}": [] for s in (0, *STRENGTHS)}}
    local: dict[Path, dict] = {}
    for session, phrase_id, clip, texts in reviewed_fields(arguments.data):
        started = time.perf_counter()
        plain = model.recognize(clip, sample_rate=RATE)
        times["plain"].append(time.perf_counter() - started)
        outputs = {"plain": [plain], **{f"rules {level}": [correct(plain, level)] for level in range(1, 6)}}
        encoded = decoder.encode(clip)
        for strength in (0, *STRENGTHS):
            name = f"hints {strength}"
            started = time.perf_counter()
            outputs[name] = decoder.search(encoded, Hints(words, strength))
            times[name].append(time.perf_counter() - started)
        # Accept a rule's change only if the engine itself considered that text.
        heard = {key(text) for text in outputs["hints 0"]}
        for level in range(1, 6):
            changed = outputs[f"rules {level}"][0]
            outputs[f"checked rules {level}"] = [changed if key(changed) in heard else plain]
        outputs = {name: [key(text) for text in texts] or [""] for name, texts in outputs.items()}
        results = [read_json(path) for path in (session / "results").glob("*.json")]
        shown = {key(r["text"]) for result in results for r in result.get("rows", []) if r["id"] == phrase_id}
        covered = any(set(text.split()) <= words for text in texts)
        rows.append({"accepted": set(texts), "shown": shown, "covered": covered, "outputs": outputs})
        local.setdefault(session, {})[phrase_id] = outputs
    for session, outputs in local.items():
        write_json(session / f"glossary-{engine}.json", outputs)
    if not rows:
        sys.exit("No reviewed fields found")
    report = {
        "engine": engine,
        "main": f"hints {MAIN_STRENGTH}",
        "variants": {name: count(rows, name) for name in rows[0]["outputs"]},
        "median_ms": {name: round(float(np.median(values)) * 1000, 1) for name, values in times.items()},
    }
    write_json(arguments.data / f"glossary-totals-{engine}.json", report)
    for name, groups in report["variants"].items():
        print(f"{name:15}", *(f"{group}: {values}" for group, values in groups.items()), sep="  ")
    print(report["median_ms"])


if __name__ == "__main__":
    main()
