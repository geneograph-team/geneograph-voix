# Glossaries

## ADDED Requirements

### Requirement: Glossary words guide recognition

The app SHALL give the engine the words of the lists chosen for the phrase's column and SHALL NOT replace recognized text afterwards.

#### Scenario: Name outside the lists

- **WHEN** a clearly recognized name is not in any list
- **THEN** it is entered as recognized

### Requirement: Lists per column

The user SHALL be able to choose several lists for a column and add words to them.

#### Scenario: New word

- **WHEN** the user adds a word
- **THEN** it is used from the next phrase on, without a restart

### Requirement: Glossary strength

The user SHALL be able to choose between normal and strong influence of the glossary. Normal SHALL be the default.

#### Scenario: Change

- **WHEN** the user changes the strength
- **THEN** it applies from the next phrase on and stays after a restart

### Requirement: Loading existing lists

The app SHALL load lists from the test build's `glossaries.json` without changing that file.

#### Scenario: Damaged file

- **WHEN** the file cannot be read
- **THEN** the app says so and its own lists stay unchanged

### Requirement: Learning approved names

When the user turns learning on, the app SHALL add names the user typed, picked or accepted to a list for their column. It SHALL be off by default.

#### Scenario: Marked name accepted

- **WHEN** the user accepts a marked name with an unknown word
- **THEN** the word is in the column's approved list and is known from the next phrase on

#### Scenario: Value nobody checked

- **WHEN** a dictated value is entered, marked or not, and the user does nothing with it
- **THEN** nothing is learned from it

#### Scenario: Correction

- **WHEN** the user undoes or corrects the only value that taught a word in this session
- **THEN** the word is removed from the approved list
