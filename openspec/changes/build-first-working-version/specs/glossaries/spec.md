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

### Requirement: Loading existing lists

The app SHALL load lists from the test build's `glossaries.json` without changing that file.

#### Scenario: Damaged file

- **WHEN** the file cannot be read
- **THEN** the app says so and its own lists stay unchanged
