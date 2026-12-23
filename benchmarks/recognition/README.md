# Speech engine test

Compares speech engines on your own dictation. You work hands-free with a real
document, every engine hears the same recording, and you mark the right texts
without seeing which engine wrote them. This is a research tool, not part of
the VoIx app.

| Engine | Runs on | Precision |
| --- | --- | --- |
| GigaAM v4 RNN-T, plain and punctuated output | CPU | int8 |
| GigaAM v4 RNN-T, plain and punctuated output | NVIDIA GPU | fp16 |
| GigaAM Multilingual v2 RNN-T | NVIDIA GPU | fp16 |
| Whisper Large v3, decoding settings of the current test build | NVIDIA GPU | float16 |

## Start

Requires 64-bit Windows, [uv](https://docs.astral.sh/uv/), an NVIDIA card with
a driver for CUDA 12, and about 9 GB of disk space. From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File benchmarks\recognition\start.ps1 -Data D:\voix-speech-test
```

The first start asks before downloading about 7.3 GB. After that the tool works
offline. The page opens at `http://127.0.0.1:8765`; close the PowerShell window
to stop the tool.

## Use

1. **Record.** Choose the microphone and work as usual. Other windows can be in
   front. Stop when the page or document is finished.
2. **Run the engines.** They run one after another so their speeds stay
   comparable. Cancelled or failed runs can be continued.
3. **Review.** Mark every right text, or type the correct one. Shortcuts are
   shown on the buttons and work with any keyboard layout. Quiet sounds that
   the phrase detector ignored come last, to count missed fields.
4. **Results.** Right answers by kind of field, letter errors, speed, memory
   and hands-free problems.

## Glossary test

`glossary.py` replays reviewed sessions and compares ways of using a glossary
with GigaAM v4. It reads the test build's `glossaries.json` without changing it:

```powershell
D:\voix-speech-test\env\Scripts\python.exe benchmarks\recognition\glossary.py --data D:\voix-speech-test --glossary <path to glossaries.json>
```

Add `--learning` to replay the fields in order
with a glossary that learns from each finished field instead, or `--marking` to
compare rules for marking uncertain fields.

| Variant | Meaning |
| --- | --- |
| plain | GigaAM v4 as it is |
| rules 1–5 | The test build's text correction at each strictness setting; 5 changes the most |
| hints 0 | A wider search (eight alternatives) without the glossary |
| hints 0.25–1.5 | The same search, rewarding glossary words by this much per letter |
| checked rules 1–5 | A rule's change is kept only if the wider search also produced that text |

"Covered" fields consist only of glossary words; the others show whether a
glossary damages names it does not contain. `ё` and `е` count as the same here,
because the glossary mostly writes `е`. All lists are used for every field,
since a recording does not say which column was meant. Add `--gpu` for the GPU
model. Printed totals and `glossary-totals-*.json` contain no texts;
`glossary-*.json` in each session does and stays private.

## Privacy

Recordings, texts and models stay in the data folder; the tool refuses a folder
inside this repository and answers only this computer. `totals.json` in each
session holds the scores without any recognized or typed text, and is the only
file to share or cite. To remove a session, delete its folder under `sessions`.

## Reading the results

- Capitals and punctuation are ignored; `ё` and `е` count as different.
- The review hides engine names, order, capitals and punctuation. Digits
  against number words can still hint at the engine.
- Times cover decoding one complete phrase. They exclude the pause that ends a
  phrase, so they are not the full delay from speech to cell. The first two
  phrases are decoded once beforehand, untimed.
- Memory is the peak for the engine's process. Graphics memory is the change
  while it ran, so close other programs that use the card.
- Whisper runs without the test build's audio and text filters. No engine gets a
  glossary, and nothing is corrected afterwards.
- Phrases are split after recording with Silero, not live.

`python -m unittest` in this folder checks the scoring and glossary logic. For a synthetic trial,
`app.py --data <folder> --import-wav <file>` adds a 16 kHz mono 16-bit WAV.

ONNX Runtime is held at 1.26 because later standard releases need CUDA 13.
