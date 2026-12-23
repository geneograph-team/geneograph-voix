"""Blind review options and scores. No audio, models or files here."""

import math
import random
import re
import statistics

CATEGORIES = ("name", "number", "text")
STATUSES = ("field", "stray", "noise", "cut", "unsure")
# Whole words only: Семён, Трифон and Столяров are names, not numbers.
_NUMBER_WORDS = re.compile(
    r"\d|\b(?:"
    r"(?:перв|втор|четв[её]рт|пят|шест|седьм|восьм|девят|десят|сорок|сот|тысячн)(?:ый|ой|ого|ое|ая|ом|ому|ую)"
    r"|трет(?:ий|ье|ьего|ья|ьем)|один|одна|одно|два|две|три|четыре|(?:пят|шест|сем|девят|десят)[ьи]|восемь|восьми"
    r"|\w+надцат\w+|(?:два|три)дцат\w+|\w+ьдесят\w*|девяност\w+|сорок|сто|двести|тр[ие]ста|\w+(?:ьсот|ист[ао])|тысяч[аи]?"
    r"|(?:январ|феврал|апрел|июн|июл|сентябр|октябр|ноябр|декабр)[ья]|марта?|мая|май|августа?"
    r")\b"
)


def normalize(text: str) -> str:
    """Ignore case, punctuation and spacing. Keep ё distinct from е."""
    return " ".join(re.sub(r"[^\w\s]|_", " ", text.lower()).split())


def options(item_id: int, texts: list[str]) -> list[str]:
    """Distinct texts, without the capitals, punctuation or order that would reveal the engine."""
    distinct = sorted({normalize(text) for text in texts} - {""})
    random.Random(f"voix-{item_id}").shuffle(distinct)
    return distinct


def guess_category(texts: list[str]) -> str:
    hits = sum(bool(_NUMBER_WORDS.search(text.lower())) for text in texts)
    return "number" if texts and hits * 2 >= len(texts) else "name"


def distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (x != y))
    return row[-1]


def share(right: int, total: int) -> dict:
    """Share with a 95% Wilson interval, which stays sensible for small counts."""
    if not total:
        return {"right": 0, "total": 0}
    z, p = 1.96, right / total
    middle = (p + z * z / (2 * total)) / (1 + z * z / total)
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return {"right": right, "total": total, "low": max(0.0, middle - spread), "high": min(1.0, middle + spread)}


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def accepted_texts(review: dict) -> set[str]:
    return {normalize(text) for text in [*review.get("right", []), review.get("typed", "")]} - {""}


def totals(phrases: list[dict], reviews: dict[str, dict], results: dict[str, dict]) -> dict:
    """Totals only: the return value never contains recognized or typed text."""
    main = [p for p in phrases if p["found"]]
    quiet = [p for p in phrases if not p["found"]]

    def with_status(items: list[dict], status: str) -> list[dict]:
        return [p for p in items if reviews.get(str(p["id"]), {}).get("status") == status]

    scored = with_status(main, "field")
    engines = {}
    for name, result in results.items():
        if result.get("error"):
            engines[name] = {"error": True}
            continue
        texts = {row["id"]: row["text"] for row in result["rows"]}
        by_category = {category: [0, 0] for category in CATEGORIES}
        edits = characters = 0
        for phrase in scored:
            review = reviews[str(phrase["id"])]
            accepted, text = accepted_texts(review), normalize(texts[phrase["id"]])
            count = by_category[review["category"]]
            count[0] += text in accepted
            count[1] += 1
            # Digits and number words can both be right, so spelling distance would mislead.
            if accepted and review["category"] != "number":
                closest = min(accepted, key=lambda value: distance(text, value))
                edits += distance(text, closest)
                characters += len(closest)
        times = [row["ms"] for row in result["rows"]]
        engines[name] = {
            "overall": share(sum(c[0] for c in by_category.values()), len(scored)),
            **{category: share(*count) for category, count in by_category.items()},
            "character_errors": edits / characters if characters else None,
            "text_on_noise": sum(bool(normalize(texts[p["id"]])) for p in with_status(main, "noise")),
            "median_ms": statistics.median(times) if times else None,
            "slow_ms": percentile(times, 0.95) if times else None,
            **{key: result[key] for key in ("load_s", "ram_mb", "vram_mb")},
        }
    return {
        "engines": engines,
        "listening": {
            "phrases": len(main),
            "reviewed": sum(str(p["id"]) in reviews for p in main),
            "scored": len(scored),
            **{status: len(with_status(main, status)) for status in STATUSES[1:]},
            "quiet": len(quiet),
            "quiet_reviewed": sum(str(p["id"]) in reviews for p in quiet),
            "missed": len(with_status(quiet, "field")),
        },
    }
