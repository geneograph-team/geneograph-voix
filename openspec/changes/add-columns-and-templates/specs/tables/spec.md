# Tables

## ADDED Requirements

### Requirement: Change columns

The user SHALL be able to add, rename, move and remove columns and change their type and options at any time.

#### Scenario: Rename and move

- **WHEN** the user renames or moves a column that has values and glossary lists
- **THEN** its values and lists stay with it, also after a restart

#### Scenario: Change the type

- **WHEN** the user changes the type of a column that has values
- **THEN** the existing text is unchanged

### Requirement: Removed columns can be restored

The app SHALL ask before removing a column with values and SHALL restore it completely on undo during the session.

#### Scenario: Undo a removal

- **WHEN** the user removes a column with values and presses undo
- **THEN** the column returns to its place with all values, marks and glossary lists

### Requirement: Usable columns

The app SHALL refuse a change that would hide values, make counters ambiguous, repeat a label or leave no column to dictate into, and say why.

#### Scenario: Second sex column

- **WHEN** a table has a sex column and the user gives another column that type
- **THEN** the change is refused with the reason

### Requirement: Column changes keep dictation safe

A column change SHALL NOT redirect a phrase to another column.

#### Scenario: Column removed during recognition

- **WHEN** the column of a phrase is removed before the phrase is recognized
- **THEN** nothing is entered and the text is shown with the reason

#### Scenario: Column moved during recognition

- **WHEN** the column of a phrase is moved before the phrase is recognized
- **THEN** the phrase is entered in that same column
