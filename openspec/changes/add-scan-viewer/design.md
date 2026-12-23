# Design

Follows the [target architecture](../../../docs/architecture.md): a preview controller
that knows nothing about tables or dictation.

## Decisions

**Two modules.** `scans.py` lists pages, reads them and remembers the position.
`ui/viewer.py` shows a page with `QGraphicsView`. The window only places the viewer
and connects keys. Neither module can change the current cell.

**Reading in the background.** One worker thread reads pages, so a large scan never
blocks the window. Each request has a number; a page that arrives after the user has
moved on is dropped. Turning pages quickly reads only the last one asked for, not all
those in between.

**Large scans.** Qt refuses images over 256 MB in memory by default. Measured on the
founder's PC with generated images:

| Image | In memory | JPEG | TIFF | Default limit |
| --- | --- | --- | --- | --- |
| 3000 × 4000 | 48 MB | 0.07 s | 0.03 s | opens |
| 6000 × 8000 | 192 MB | 0.3 s | 0.12 s | opens |
| 9000 × 12000 | 432 MB | 0.65 s | 0.22 s | **refused** |

Raise the limit to 1 GB. Keep the current page in full and read the next one ahead only
if it needs less than 200 MB, because recognition already uses about 1.1 GB. If a page
is over the limit, load it at reduced size and say so; formats that cannot be reduced
while reading show an error. Half and quarter sizes are prepared in the background, so a
zoomed-out page stays readable without slowing the window.

**Pages.** An item is an image file, and it can hold several pages (TIFF). The label
shows "12 of 240", plus "page 2 of 3" when needed. Pages in a file are counted when
it is opened, so a large folder opens quickly. Next and previous move through pages, then
to the next file. The camera's stored orientation is applied.

**View while turning pages.** Zoom, fit and rotation stay, because scans in one folder
usually share them. The new page starts at its top left.

**Focus.** Mouse work on the scan leaves the keyboard in the table, like the toolbar
buttons. F6 moves between table, toolbar and scan.

**Keys.** They work from the table, also while listening and with the Russian layout:

| Key | Action |
| --- | --- |
| Ctrl+Page Down, Ctrl+Page Up | Next, previous page |
| Ctrl+Plus, Ctrl+Minus | Zoom |
| Ctrl+0 | Fit to width; again for whole page |
| Ctrl+R, Ctrl+Shift+R | Rotate right, left |
| Ctrl+mouse wheel, drag | Zoom at the pointer, move the scan |

**Layout.** A `QSplitter` holds the viewer and the table; the glossary stays docked beside
the table. The three layout buttons from the mockup return to the toolbar. The table
and the scan both keep a usable width and share the rest 3 to 2. Layout and
divider position are remembered. Until a scan is opened, the app starts as today,
with the table only. A hidden scan is not loaded, and its keys do nothing. Below 1250 pixels
the toolbar drops "Current cell", which the table highlights anyway.

**Remembered position.** File path, page, zoom or fit, rotation and place on the page, as
one setting. If the file is gone, the viewer says so, and the position is kept until another
scan is shown, so a disconnected drive loses nothing. The path
is private: it never goes into CSV or later project exports.

## Risks

- Reading a large page could delay the sound callback and lose speech. Measured in step 1
  with 40 seconds of recorded speech fed in real time while 66 pages of 48 and 108
  megapixels were read one after another: all 18 phrases were identical, and the callback
  was at most 32 ms late. No real microphone or recognition ran in this check.
- Real scans may be larger or stored differently from the generated ones. The founder's
  session covers this.
