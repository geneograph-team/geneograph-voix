# Add the macOS version

**Status:** requested by the founder on 2026-12-27. Built and tried by the founder; macOS 14 is untested, see [tasks](tasks.md).

## Why

The founder also works on a Mac. The app was written for Windows only.

## Scope

- Macs with Apple Silicon and macOS 14 or later.
- The same app and version as on Windows, from the same source.
- One `.dmg` with the app and the speech model, without paid signing.

Speech runs on the processor only. The setting for graphics cards and its 474 MB model are left out.

## Decisions

- **Runtime:** the standard `onnxruntime` package, in the version Windows uses as `onnxruntime-directml`.
- **Qt 6.11 instead of 6.12.** PySide6 6.12.1 for macOS needs a system function added in macOS 15.4, so
  it cannot start on macOS 14. Check this again before moving to a newer version.
- **Keys:** Cmd replaces Ctrl and Option replaces Alt, as Qt does by itself. F keys are shown with Fn.
- **Settings menu:** Qt reserves Cmd+Comma for the Settings item in the app menu, so that item is used.
- **Microphone:** without permission macOS sends silence instead of an error, so VoIx asks before listening
  and explains how to allow it.
- **Signing:** signed without a certificate, which Apple Silicon requires. macOS refuses the first start until
  the user allows it, and may ask for the microphone again after an update.

## Not in this change

Intel Macs, the App Store, signing with a certificate, recognition on the graphics part of Apple chips, and CI.
