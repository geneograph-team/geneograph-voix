<p align="center">
  <img src="packaging/logo.svg" width="112" alt="GeneoGraph VoIx logo">
</p>

<h1 align="center">GeneoGraph VoIx</h1>

<p align="center">
  Read old records aloud. VoIx writes them into your table.
</p>

<p align="center">
  <b>English</b> · <a href="README.ru.md">Русский</a>
</p>

VoIx is a free desktop app for people who index Russian-language archival records, such as
parish registers and census lists. You keep your eyes on the document and read. Each phrase goes
into the current cell, and VoIx moves on to the next field by itself. Speech is recognized on your own
computer, without the internet.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/workspace-en-dark.png">
    <img src="docs/images/workspace-en-light.png" alt="VoIx with a scan of a register on the left and a table being filled by voice on the right">
  </picture>
</p>

<p align="center"><i>The scan and the records in this picture are invented.</i></p>

## Download

| Windows | Mac |
| --- | --- |
| **[Download for Windows](https://github.com/geneograph-team/geneograph-voix/releases/download/voix-v0.2.0/GeneoGraph-VoIx-0.2.0-setup.exe)** | **[Download for Mac](https://github.com/geneograph-team/geneograph-voix/releases/download/voix-v0.2.0/GeneoGraph-VoIx-0.2.0-arm64.dmg)** |
| Windows 10 (version 1809 or later) or 11, 64-bit | Apple Silicon (M1 or later), macOS 14 or later |
| Version 0.2.0, 664 MB | Version 0.2.0, 253 MB |

Everything is included, also the speech model. After the download you need no internet.

VoIx is new and still being tested, so please [tell us](https://github.com/geneograph-team/geneograph-voix/issues)
what goes wrong, and export your tables now and then.

## Install

VoIx is free and has no paid certificate, so Windows and macOS do not know the publisher and warn you
the first time. Download it only from this page.

### Windows

1. Open the downloaded `.exe` file.
2. If a blue window says that Windows protected your PC, choose **More info**, then **Run anyway**.
3. Follow the installer. You need no administrator rights. Tick the desktop shortcut if you want one.
4. Start **GeneoGraph VoIx** from the Start menu.

### Mac

1. Open the downloaded `.dmg` file and drag **GeneoGraph VoIx** to **Applications**.
2. Open VoIx from **Applications**. macOS refuses the first time; close that message.
3. Open **System Settings → Privacy & Security**, scroll down and choose **Open Anyway** beside VoIx. Confirm
   if macOS asks. This is needed only once for each version.
4. When you first listen, allow VoIx to use the microphone.

**To update,** close VoIx and install the new version the same way. Your tables stay.

## What it does

- **Hands-free dictation.** No key to hold and no pause button between fields. Turn pages or use
  another program while you read; a phrase always lands in the cell where you started it.
- **Three guesses for every phrase.** If the first one is wrong, press Alt+1, 2 or 3. Names VoIx
  is unsure about are marked with "?", and F8 goes through them later.
- **Your own glossaries.** Give each column lists of names or places, and VoIx listens for them. It
  can also learn the names you approve.
- **Dates and numbers in digits.** "Двенадцатое марта тысяча восемьсот сорок седьмого года" becomes
  12.03.1847. Spoken punctuation becomes marks.
- **Scans beside the table.** Open images or a whole folder, zoom, rotate and turn pages.
- **Tables for any record.** Choose your own columns and save them as templates. Templates for births,
  marriages, deaths and census lists are included.
- **Excel and CSV.** Import and export both.
- **Interface** in English, Russian and Ukrainian, light or dark, in three text sizes.

Dictation is in Russian only.

## Private by design

Your voice, scans and records stay on your computer. There is no account, no telemetry and no cloud.
VoIx goes online only if you ask it to check for updates.

## Tested computers

| | Windows | Mac |
| --- | --- | --- |
| Tested on | Windows 10 | macOS 26 |
| Graphics card | Optional, can be about twice as fast | Not used |

VoIx used about 1.1 GB of memory in our tests.

## Get started

1. Click the cell where you want to begin.
2. Press F1 and read the first field aloud.
3. Go on reading. Press F1 again to pause.
4. Press F8 to go through the values marked with "?".

The [user guide](docs/user-guide.md) covers the keys, glossaries, columns, templates and scans.

## How accurate is it?

In a small test with one voice and that person's glossary, 94 of 104 fields, almost all of them names,
were right at once. For 103 of them the right text was among the three guesses. Your voice, microphone and
records will give other results. [How it was tested](docs/technical-research.md#glossary-test-2026-12-23).

## Help and contribute

- **Something wrong or missing?** [Open an issue](https://github.com/geneograph-team/geneograph-voix/issues).
  Please leave out recordings and personal data: issues are public.
- **Want to work on the code?** Start with [running from source](docs/building.md), the
  [architecture](docs/architecture.md) and the [source map](docs/source-map.md). Pull requests are welcome;
  the maintainer decides on merging. The [contributor guidelines](AGENTS.md) apply to people and AI agents.
- **Where is it going?** See the [product vision](docs/product-vision.md) and the
  [release requirements](docs/release-requirements.md). All documents are listed in the
  [documentation overview](docs/documentation-architecture.md#ownership-map).

VoIx is developed with AI assistance under human oversight.
[How that works](docs/development-workflow.md).

## License

VoIx is free software under the [GNU General Public License, version 3](LICENSE.txt).

It is built with [GigaAM v4](https://github.com/salute-developers/GigaAM) by Sber for speech recognition,
[Silero VAD](https://github.com/snakers4/silero-vad) for finding speech, [ONNX Runtime](https://onnxruntime.ai/)
and [Qt](https://www.qt.io/). Their licenses come with the installers.
