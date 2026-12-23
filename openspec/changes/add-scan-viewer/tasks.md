# Tasks

Each numbered step is one commit that leaves the app working. The founder can try the
viewer from step 2.

## 1. Reading scans

- [ ] 1.1 Page list with natural order, supported formats and several pages in one file.
- [ ] 1.2 Background reading with dropped stale pages, reading ahead and memory limits.
- [ ] 1.3 Tests: damaged, missing and oversized files, fast page turning, names in Russian,
  original files unchanged.
- [ ] 1.4 Turn large pages while simulated audio is dictated: no phrase is lost.

## 2. Viewer in the window

- [ ] 2.1 Page turning, zoom, fit, dragging and rotation, in light and dark themes.
- [ ] 2.2 Three layouts with a remembered divider; check at 1366 and 1100 pixels wide with the
  glossary open.
- [ ] 2.3 Keys and focus; tests that no viewer action changes the current cell, an open
  edit or a phrase being recognized.

## 3. Continue where you stopped

- [ ] 3.1 Remember and restore the position; handle a missing file or folder.

## 4. PDF (only if approved)

- [ ] 4.1 Add pypdfium2 to the lock file and open PDFs through the same page list.
- [ ] 4.2 Tests: several pages, damaged and password-protected files.
- [ ] 4.3 Update the release requirements and data contract.

## 5. Acceptance

- [ ] 5.1 Founder session with real scans: at least 20 page turns while dictating. Founder
  notes wrong cells, lost phrases, slow pages and files that do not open.
- [ ] 5.2 Update docs, integrate the spec and archive this change.
