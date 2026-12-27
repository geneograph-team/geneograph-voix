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

### Requirement: One copy for emergencies

The app SHALL keep one consistent copy of its data, made at start and renewed after changes. It SHALL NOT replace the copy with damaged data.

#### Scenario: Start

- **WHEN** the app starts with existing data
- **THEN** a consistent copy exists before any change is made

#### Scenario: Damaged or missing file

- **WHEN** the records file is damaged or missing at start and a copy exists
- **THEN** the app offers to restore the copy, and a damaged file is kept under another name

### Requirement: Folders

The user SHALL be able to keep tables in folders. Deleting a folder SHALL move its tables to the trash.

#### Scenario: Records with projects

- **WHEN** the app opens records saved with several projects
- **THEN** each project is a folder with the same tables, and a single project is left out
