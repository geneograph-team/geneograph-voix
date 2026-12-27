# Dates and numbers

## ADDED Requirements

### Requirement: Written dates and numbers

In columns of these types the app SHALL enter spoken dates as day.month.year and spoken numbers as digits.

#### Scenario: Full date

- **WHEN** the user says "двенадцатое марта тысяча восемьсот сорок седьмого года" in a date column
- **THEN** "12.03.1847" is entered

#### Scenario: Other column types

- **WHEN** the same words are said in a text column
- **THEN** they are entered in words

### Requirement: Nothing is invented

The app SHALL NOT add a missing part of a date, convert between calendars or change typed text.

#### Scenario: No year

- **WHEN** the user says only a day and a month
- **THEN** only the day and the month are entered

#### Scenario: Not a date

- **WHEN** the words do not form a valid date or number
- **THEN** they are entered as heard

### Requirement: Words stay available

The app SHALL offer the words as heard among the guesses for a converted value.

#### Scenario: Prefer words

- **WHEN** the user picks the guess in words
- **THEN** the cell holds the words

### Requirement: Doubtful values are marked

The app SHALL mark a date or number when a guess with a different value is close, even if all words are known.

#### Scenario: Similar numbers

- **WHEN** "двенадцатое" and "тринадцатое" are almost equally likely
- **THEN** the value is marked and both are offered
