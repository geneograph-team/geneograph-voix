# Scan viewer

## ADDED Requirements

### Requirement: Open local scans

The app SHALL open a supported file or a folder of supported files and offer its pages in natural order.

#### Scenario: One image

- **WHEN** the user opens one image
- **THEN** it is shown and the other images in its folder can be reached with next and previous

#### Scenario: File cannot be shown

- **WHEN** a file is damaged, missing or not supported
- **THEN** the viewer says which file and why, and the user can go on to the next one

### Requirement: Viewing does not disturb indexing

Viewer actions SHALL NOT change the current cell, an open edit, listening or the cell a phrase is bound to.

#### Scenario: Page turned during speech

- **WHEN** the user turns the page while a phrase is spoken or recognized
- **THEN** the phrase is entered in the cell it was bound to

#### Scenario: Large scan

- **WHEN** a large page is loading
- **THEN** the table stays usable and no speech is lost

#### Scenario: Fast page turning

- **WHEN** the user turns several pages before the first has loaded
- **THEN** only the last page asked for is shown

### Requirement: Adjust the view

The user SHALL be able to zoom, fit, move and rotate the scan with the mouse, and turn, zoom, fit and rotate with the keyboard from the table. The mouse wheel SHALL zoom at the pointer, and arrows at the left and right edge SHALL turn pages.

#### Scenario: First and last page

- **WHEN** the first or last page is shown
- **THEN** the arrow that leads nowhere is hidden

#### Scenario: Next page

- **WHEN** the user zooms or rotates and then turns the page
- **THEN** the zoom and rotation stay and the new page starts at its top left

### Requirement: Layouts

The user SHALL be able to show the scan beside the table, above the table, or not at all.

#### Scenario: Restart

- **WHEN** the user changes the layout or divider and restarts the app
- **THEN** the same layout is shown

### Requirement: Continue where the user stopped

The app SHALL remember the last scan, page and view on this computer only.

#### Scenario: Reopen

- **WHEN** the user restarts the app
- **THEN** the last page opens at the same place, zoom and rotation

#### Scenario: Scan moved away

- **WHEN** the last file no longer exists
- **THEN** the app starts normally and the viewer says the file was not found

### Requirement: Scans are only read

The app SHALL NOT change, copy, move or upload scans, and SHALL NOT include their paths in exports.

#### Scenario: Rotate

- **WHEN** the user rotates a scan
- **THEN** only the view changes and the file stays identical
