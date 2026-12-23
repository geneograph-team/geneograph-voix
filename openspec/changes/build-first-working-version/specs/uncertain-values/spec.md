# Uncertain values

## ADDED Requirements

### Requirement: Marking

The app SHALL mark a recognized value as uncertain when it contains a word outside the column's glossary lists and the best guess is close to the second. Marking SHALL NOT interrupt listening.

#### Scenario: Close guesses with an unknown word

- **WHEN** both conditions are met
- **THEN** the value is entered and marked with a sign as well as a color

#### Scenario: All words known

- **WHEN** every word is in the column's lists
- **THEN** the value is not marked

#### Scenario: Column without lists

- **WHEN** the column has no glossary lists
- **THEN** only the closeness of the guesses decides

### Requirement: Quick fix

The app SHALL offer up to three guesses for a recognized value and enter the chosen one with one key press.

#### Scenario: Choose another guess

- **WHEN** the user presses Alt+2
- **THEN** the second guess replaces the value and the mark is removed

#### Scenario: Undo

- **WHEN** the user undoes the choice
- **THEN** the earlier value and its mark return

### Requirement: Checking marked values

The app SHALL let the user step through marked values.

#### Scenario: Check

- **WHEN** the user presses F8 while listening
- **THEN** listening pauses and the next marked value is selected

#### Scenario: Finished

- **WHEN** the last marked value is resolved
- **THEN** the earlier cell is selected again and listening resumes
