# Dictation

## ADDED Requirements

### Requirement: Hands-free listening

The app SHALL keep listening after it is started, without a held key, until the user pauses it or the microphone fails.

#### Scenario: Long session

- **WHEN** the user reads fields with pauses for one hour
- **THEN** listening does not stop by itself

#### Scenario: Another window in front

- **WHEN** the user works in another program while reading
- **THEN** phrases are still recognized and entered

#### Scenario: Microphone lost

- **WHEN** the microphone is disconnected
- **THEN** the app shows that listening stopped and why, and keeps all entered values

### Requirement: Phrases keep their cell

A phrase SHALL be entered only in the cell it was bound to when it began.

#### Scenario: User moves on

- **WHEN** the user selects another cell while a phrase is being recognized
- **THEN** the text goes to the original cell and the selection stays where the user put it

#### Scenario: Fast reading

- **WHEN** the user starts the next field before the previous one is recognized
- **THEN** the values land in consecutive fields in the order they were spoken

#### Scenario: Cell changed meanwhile

- **WHEN** the bound cell was edited or its row deleted after the phrase began
- **THEN** nothing is overwritten, and the recognized text and the reason are shown

### Requirement: Automatic advance

The app SHALL move to the next field after a phrase is entered, except in append columns.

#### Scenario: Ordinary column

- **WHEN** a value is entered and the user has not moved
- **THEN** the next field becomes current

#### Scenario: Append column

- **WHEN** several phrases are read into an append column
- **THEN** they are joined in order and the field stays current until the user moves on

#### Scenario: Nothing recognized

- **WHEN** a sound gives no text
- **THEN** no cell changes and the current field stays

### Requirement: Pause and cancel

Pause SHALL finish the phrase in progress and accept no new speech. Cancel SHALL discard phrases not yet entered.

#### Scenario: Pause

- **WHEN** the user presses F1 while a phrase is being recognized
- **THEN** that phrase is entered and later speech is ignored

#### Scenario: Cancel

- **WHEN** the user presses Escape while a phrase is being recognized
- **THEN** nothing is entered for it
