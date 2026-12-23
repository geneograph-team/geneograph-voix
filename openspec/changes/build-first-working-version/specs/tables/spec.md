# Tables

## ADDED Requirements

### Requirement: Exact text

The app SHALL store and export cell text exactly as entered or recognized.

#### Scenario: Reopen

- **WHEN** a value with leading zeros, historical letters or spaces is saved and the app is restarted
- **THEN** the value is unchanged

### Requirement: Automatic saving

The app SHALL save every change as one transaction before showing it as saved.

#### Scenario: Sudden stop

- **WHEN** the process is ended after a change is shown as saved
- **THEN** the change is present after restart

#### Scenario: Save fails

- **WHEN** a change cannot be written
- **THEN** the app says so, does not show it as saved and does not advance

### Requirement: Undo and redo

Undo and redo SHALL cover typed, dictated and corrected values and added or cleared rows during a session.

#### Scenario: Undo dictation

- **WHEN** the user undoes a dictated value
- **THEN** the cell returns to its earlier content

### Requirement: Counters from the sex column

The app SHALL calculate the total, male and female counters from row order and the sex column only.

#### Scenario: Unknown sex

- **WHEN** the sex cell is empty or has another value
- **THEN** the row counts in neither the male nor the female sequence

### Requirement: CSV export

The app SHALL export a table to CSV without changing the table.

#### Scenario: Formula-like text

- **WHEN** a value begins with a character that spreadsheets treat as a formula
- **THEN** the user is told how it is exported and can choose exact text

### Requirement: Backups

The app SHALL make a dated backup of its data at start and keep the last ten.

#### Scenario: Start

- **WHEN** the app starts with existing data
- **THEN** a consistent copy exists before any change is made
