# macOS

## ADDED Requirements

### Requirement: Microphone permission

On macOS the app SHALL make sure it may use the microphone before it listens.

#### Scenario: First use

- **WHEN** the user starts listening and macOS has never asked
- **THEN** macOS asks, and listening starts once the user allows it

#### Scenario: Refused

- **WHEN** the user starts listening without permission
- **THEN** the app does not listen, explains where to allow it and offers to open that place

### Requirement: Recognition on the processor

On macOS the app SHALL recognize speech on the processor and offer no graphics card setting.

#### Scenario: Records from Windows

- **WHEN** the settings come from a computer where a graphics card was chosen
- **THEN** the processor is used without an error

### Requirement: Keys of a Mac

On macOS the app SHALL accept and show the keys as they are on a Mac keyboard.

#### Scenario: Shortcuts

- **WHEN** a hint names a shortcut
- **THEN** it says Cmd, Option and Fn+F1 instead of Ctrl, Alt and F1

#### Scenario: Delete key

- **WHEN** the user presses delete with cells selected
- **THEN** the cells are emptied

### Requirement: Disk image

The macOS version SHALL come as one disk image that works offline, with the speech model and all licenses.

#### Scenario: Install

- **WHEN** the user drags the app to Applications and allows its first start
- **THEN** it finds its speech model and keeps records in the user's Application Support folder
