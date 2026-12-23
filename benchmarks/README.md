# Benchmark conventions

Reproducible comparative recognition, correction and runtime evaluation. The
[speech engine test](recognition/README.md) compares recognition engines on the
founder's own dictation; see the
[first results](../docs/technical-research.md#founder-dictation-test-2026-12-23). Correction and full
workflow benchmarks do not exist. See the
[release requirements](../docs/release-requirements.md).

Use matched archival field recordings/reference text, including Russian
given names, surnames, patronymics, historical and uncommon forms, dates,
places, comments, inflected names, natural ё and stress, split/merged words,
long godparent/family descriptions, short pauses, silence and noise. Only Russian
recognition is evaluated; Ukrainian speech is out of scope. Use synthetic,
appropriately licensed or explicitly authorized data. Private inputs remain
local; record anonymized aggregate results only.

Record model/version and quantization, engine/runtime, hardware and OS,
CPU/GPU, provider, driver/runtime versions, precision, threads, RAM/VRAM,
recording conditions, workload and latency boundaries.
Distinguish cold startup, warm decoding, speech-to-cell latency and full
indexing workflow. Include hands-free sessions: reading aloud while navigating
cells and pages, speech not meant for the table, and long listening periods.
Compare exact field accuracy before/after correction,
harmful corrections, rejected/dropped speech, manual edits, records/hour,
peak memory, CPU use and distribution size. Include manual typing and the
current build as baselines where feasible. Include low-end CPU, i7-12700KF
and RTX 4070 Ti reference workloads where available. Compare same model and
precision across devices separately from model/precision changes; measure
sustained live microphone throughput as well as replay. Repeat comparisons
under matched conditions and report variation, limitations and failed runs.

Do not set hardware-dependent assertions in deterministic regression tests.
Keep reusable harnesses and appropriately licensed small fixtures when
introduced; keep large models, recordings, logs and ad hoc outputs local.
Document exact commands and evidence with the research work. See
[tests](../tests/README.md) for correctness checks.
