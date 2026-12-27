# Contributing to VoIx

Thank you for helping. You can write in English or Russian.

## Report a problem or an idea

[Open an issue](https://github.com/geneograph-team/geneograph-voix/issues) and say what you did, what you
expected and what happened, with your system and the version of VoIx. Issues are public: leave out
recordings, archival records and personal data.

## Change the code

1. For anything larger than a small fix, open an issue first, so that we agree on the direction.
2. [Run VoIx from source](docs/building.md). The app is in `src/voix`, its tests are in `tests`.
3. Keep a pull request to one complete change, with its tests, translations and documentation.
4. Run the [checks](docs/building.md#checks). They need no microphone and no speech models.

The maintainer decides on merging.

## What matters to us

- **Exact text.** Names and dates in records are evidence. Never change them silently.
- **Safe records.** A change to stored data needs a versioned upgrade and a test that opens records of the
  previous version. Never test with your only copy.
- **Offline.** No accounts, telemetry or network use, except the check for updates that the user asks for.
- **Simple code.** Fix the cause, reuse what is there, and add a dependency only after we agreed on it.
- **Everyone can use it.** Everything works with the keyboard, and color is never the only sign.
- **Invented data only.** Tests, pictures and examples never contain real records or recordings.

## Commits

One commit per logical change. The first line is a short command, such as `Fix the order of imported rows`.
Say honestly if AI tools helped.

Contributions are published under the [GPL-3.0 license](LICENSE.txt).
