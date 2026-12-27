# Templates

## ADDED Requirements

### Requirement: Templates hold columns only

The user SHALL be able to save the columns of a table as a template, which SHALL NOT contain records.

#### Scenario: Save

- **WHEN** the user saves a table with records as a template
- **THEN** the template has its columns, options, widths and glossary lists, but no cell values and no year for dates

### Requirement: Tables from templates

The user SHALL be able to create a table from a ready-made or own template.

#### Scenario: Independent afterwards

- **WHEN** the user changes a template or a table made from it
- **THEN** the other stays as it was

#### Scenario: Template deleted

- **WHEN** the user deletes a template
- **THEN** tables made from it keep their columns and records

### Requirement: Manage templates

One window, reachable from the toolbar and from the dialog for a new table, SHALL let the user add, copy, rename, delete and use templates and add, change, move and remove their columns. Ready-made templates SHALL be changed and deleted in the same way.

#### Scenario: Ready-made template deleted

- **WHEN** the user deletes a ready-made template and restarts the app
- **THEN** it does not come back unless the user asks for it

#### Scenario: Column moved

- **WHEN** the user moves a column in a template
- **THEN** its options and glossary lists move with it

### Requirement: New table from the window for tables

The window that shows folders and tables SHALL offer a new table in the selected folder.

### Requirement: Existing records survive the new version

The app SHALL open records saved before templates existed without changing them, after making a copy.

#### Scenario: First start

- **WHEN** the app opens a file from the earlier version
- **THEN** all tables, columns, values and glossary choices are the same as before
