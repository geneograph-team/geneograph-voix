# Run and build VoIx from source

## Run

The app lives in `src/voix` and needs [uv](https://docs.astral.sh/uv/):

```powershell
uv sync --locked
uv run voix
```

Without the installer, choose the folder with the speech models on the first F1. It must
contain `gigaam-v4` and `silero-vad`. This downloads about 730 MB, on a Mac 260 MB, and checks
every file:

```powershell
uv run --locked packaging/models.py <models folder>
```

Set `VOIX_DATA` to another folder to keep test records apart from real ones.

## Build the installers

Build the Windows installer into `dist` with [Inno Setup 7](https://jrsoftware.org/isinfo.php) and
those models:

```powershell
uv run --locked packaging/build.py --models <models folder> --inno <Inno Setup folder>
```

On a Mac with Apple Silicon, build the disk image into `dist`. It needs no paid certificate and
leaves out the model for graphics cards:

```sh
uv run --locked packaging/build_mac.py --models <models folder>
```

On GitHub, **Actions**, **Test and build** does all of this for both systems, by hand or for a tag such
as `voix-v0.2.0`. It also checks that the packed apps start and recognize speech made by the
computer. The installers stay on the page of the run for 3 days; nothing is published.

## Checks

```powershell
uv run ruff format --check
uv run ruff check
uv run pyright
uv run pytest
```
