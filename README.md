# GeneoGraph Voice Indexer

VoIx is a free, open-source desktop application for voice-driven archival
indexing. Dictate names, dates and other information from historical records
directly into customizable tables, with local speech recognition and
column-specific glossary correction.

**Status:** functional test build, not a full release. Windows is the first
release target; macOS is desirable but not a release blocker. The current
build may require model downloads; the release goal is a fully offline installer.

## Documentation

- [Product vision](docs/product-vision.md)
- [Current features](docs/current-features.md)
- [Current architecture (test build)](docs/current-architecture.md)
- [Target architecture](docs/architecture.md)
- [Logical data contract](docs/data-contract.md)
- [Known issues](docs/known-issues.md)
- [Release requirements](docs/release-requirements.md)
- [Technical research and candidate architecture](docs/technical-research.md)
- [Recommended coding principles](docs/coding-principles.md)
- [Documentation architecture](docs/documentation-architecture.md)
- [Repository structure and future direction](docs/repository-structure.md)
- [Source map](docs/source-map.md)
- [AI-assisted development workflow](docs/development-workflow.md)
- [OpenSpec workflow](openspec/README.md)
- [Testing](tests/README.md) and [benchmarks](benchmarks/README.md)
- [Contributor and agent guidelines](AGENTS.md)
- [Git branching model](docs/git-branching-model.md) and
  [commit style](docs/git-commit-style.md)

VoIx is developed with AI assistance under human maintainer oversight. See the development workflow for review, verification and attribution expectations.

Preliminary technical research is consolidated in the research register
and linked issues. CPU and NVIDIA CUDA are release targets; practical
validation and the implementation roadmap remain pending.

## New app (in development)

The rewrite lives in `src/voix`. It needs [uv](https://docs.astral.sh/uv/) and 64-bit
Windows:

```powershell
uv sync --locked
uv run voix
```

On the first F1 the app asks for the folder with the speech models. It must contain
`gigaam-v4` and `silero-vad`, as downloaded by the
[recognition test tool](benchmarks/recognition/README.md) into its `models` folder.
The app itself never downloads anything.

| Key | Action |
| --- | --- |
| F1 | Start or pause listening |
| Alt+1, 2, 3 | Choose one of the guesses for the last value |
| F8 | Go through the values marked "?" |
| Enter | Accept a marked value, or go to the next field |
| Tab, Shift+Tab | Next or previous field |
| F2 or typing | Edit the cell |
| Delete | Empty the selected cells |
| Esc | Forget phrases not entered yet, or stop checking |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| F6 | Move between the table, the toolbar and the scan |
| Ctrl+Page Down, Ctrl+Page Up | Next or previous page of the scan |
| Ctrl+Plus, Ctrl+Minus | Zoom the scan; Ctrl+mouse wheel zooms at the pointer |
| Ctrl+0 | Fit the scan to the width, again for the whole page |
| Ctrl+R, Ctrl+Shift+R | Turn the scan right or left |

To read scans in the same window, choose a layout with the buttons beside **Glossary**, then
**Open** an image or a folder (JPEG, PNG, TIFF, BMP, WebP). Files are only read. The app
remembers the last page on this computer. Scans in PDF are not supported yet.

Under **•••**, **Glossary strength** sets how much your lists influence recognition. Try
**Strong** if names from your lists are still often wrong.

Tick **Learn names I approve** in the Glossary panel to let the app remember names you type,
pick or accept with Enter. They appear in lists called "Approved: ...", where you can remove
them.

Right-click a row to insert or delete rows. Records are saved after every change in
`voix.db` in the app's local data folder, with the last ten start-up copies beside it. Set
`VOIX_DATA` to another folder to try the app apart from real records.

Checks:

```powershell
uv run ruff format --check
uv run ruff check
uv run pyright
uv run pytest
```

They cover the new code only; the test build in `src/geneograph_voix` is kept as
reference and is not checked.

## Test build

The build instructions below describe the existing test build. They are
retained for reference; clean installations and packaged startup on each
platform have not been verified as part of this documentation review.

## Requirements

- Python 3.10

## Build

### Windows

Configure virtual environment:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt --cache-dir .pip
pip install -r src\geneograph_voix\requirements.txt --cache-dir .pip
pip install -r src\geneograph_voix\requirements_cuda.txt --cache-dir .pip
```

Pack modules:

```powershell
pyinstaller --clean --noconfirm --distpath dist --workpath build src\geneograph_voix\geneograph_voix.spec
```

Deactivate virtual environment:

```powershell
deactivate
```

### macOS

Configure virtual environment:

```sh
python3 -m venv .venv
chmod +x .venv/bin/activate
./.venv/bin/activate
```

Install dependencies:

```sh
python3 -m pip install -r requirements.txt --cache-dir .pip
python3 -m pip install -r src/geneograph_voix/requirements.txt --cache-dir .pip
```

Pack modules:

```sh
pyinstaller src/geneograph_voix/geneograph_voix.spec
```

Deactivate virtual environment:

```sh
deactivate
```

## License

Contents of this repository licensed under terms of the __GNU GPL 3 license__ unless otherwise specified. See [LICENSE.txt](./LICENSE.txt) file for details
