# Dates and numbers

## ADDED Requirements

### Requirement: Written dates and numbers

In columns of these types the app SHALL enter spoken dates as day.month.year and spoken numbers as digits.

#### Scenario: Full date

- **WHEN** the user says "двенадцатое марта тысяча восемьсот сорок седьмого года" in a date column
- **THEN** "12.03.1847" is entered

#### Scenario: Text columns

- **WHEN** a sentence with a date or a number is said in a text column
- **THEN** they are written in digits, unless the user turned this off
- **AND** words that are rarely meant as numbers, such as "первый" or "один", stay

#### Scenario: Names

- **WHEN** number words are said in a name column
- **THEN** they are entered in words

### Requirement: Nothing is invented

The app SHALL NOT add a missing part of a date, convert between calendars or change typed text, except for a year that the user chose for the column.

#### Scenario: No year

- **WHEN** the user says only a day and a month and the column has no chosen year
- **THEN** only the day and the month are entered

#### Scenario: Chosen year

- **WHEN** the column has a chosen year and the user says or types only a valid day and month
- **THEN** the date is entered with that year, and existing values do not change

#### Scenario: Said year

- **WHEN** the user gives another year with the date or in the next phrase of a column that adds phrases
- **THEN** the date has the year that the user gave

#### Scenario: Not a date

- **WHEN** the words in a date column do not form a valid date
- **THEN** only their numbers are written in digits, such as "30 февраля"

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

### Requirement: Spoken punctuation

In text and name columns the app SHALL write spoken names of punctuation marks as marks, unless the user turned this off.

#### Scenario: Comma

- **WHEN** the user says "Иван Петров запятая крестьянин"
- **THEN** the mark is entered without a space before it

### Requirement: Adding phrases

The user SHALL be able to choose for each column whether a phrase is added to the text of a cell or replaces it.

#### Scenario: Date in two parts

- **WHEN** such a date column receives a day and month, and then a year
- **THEN** the cell holds one date

### Requirement: Columns from before column types

Columns named "Дата" or "Страница" of the type text SHALL get the types date and number once. Their values SHALL stay unchanged.
