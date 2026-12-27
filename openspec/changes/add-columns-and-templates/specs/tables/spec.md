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

#### Scenario: Counter becomes a typed column

- **WHEN** the user gives a counter another type
- **THEN** its numbers stay as values that can be edited, and undo restores the counter

### Requirement: No column is closed for good

Every column except a counter SHALL accept typing, dictation and glossary lists. The app SHALL say that a counter counts by itself and offer to change its type when the user tries to type there.

### Requirement: Long text can be read

The user SHALL be able to choose for each column whether long text wraps. Rows SHALL then be as high as their text needs.

### Requirement: Removed columns can be restored

The app SHALL ask before removing a column with values and SHALL restore it completely on undo during the session.

#### Scenario: Undo a removal

- **WHEN** the user removes a column with values and presses undo
- **THEN** the column returns to its place with all values, marks and glossary lists

### Requirement: Usable columns

The app SHALL refuse a change that would hide values, add a second counter, repeat a label or leave no column to dictate into, and say why.

#### Scenario: Second counter

- **WHEN** a table has a counter and the user gives another column that type
- **THEN** the change is refused with the reason

### Requirement: Columns for sex and for counting men and women

Records from versions with these types SHALL open with the sex column as text and the counters of men and women as number columns.

#### Scenario: Upgrade

- **WHEN** the app opens such records
- **THEN** every value stays, and the numbers that the counters showed are saved as values

### Requirement: Column changes keep dictation safe

A column change SHALL NOT redirect a phrase to another column.

#### Scenario: Column removed during recognition

- **WHEN** the column of a phrase is removed before the phrase is recognized
- **THEN** nothing is entered and the text is shown with the reason

#### Scenario: Column moved during recognition

- **WHEN** the column of a phrase is moved before the phrase is recognized
- **THEN** the phrase is entered in that same column
