# Add the scan viewer

**Status:** proposed on 2026-12-23. Waiting for founder approval; nothing is built.

## Why

The founder reads scans while dictating and looked for the viewer in the first working
version. Today the scan needs another program, which covers the table or takes its focus.
A viewer in the same window keeps the scan, the current cell and marked names in sight.

## What the founder can do with it

1. Open an image or a folder of images. Opening one image also gives access to the
   others in its folder, in natural order (2 before 10).
2. Show the scan beside the table, above it, or hide it. The divider can be dragged.
3. Turn pages, zoom, fit to width or whole page, drag the scan around and rotate it.
4. Do all of this while dictating. The current cell and the keyboard stay in the table.
5. Close the app and continue later on the same page, at the same place and zoom.
6. Open a PDF in the same way (step 4 of the tasks, see the decision below).

## Decision for the founder: PDF

The [release requirements](../../../docs/release-requirements.md) and the
[data contract](../../../docs/data-contract.md) put PDF after the first release. This plan
proposes moving it forward, because archives often supply scans as PDF. It needs one new
package, pypdfium2 5.16 (4.3 MB, BSD-3-Clause and Apache-2.0). Without approval, step 4 is
left out and the rest does not change. DjVu stays deferred.

## Not in this change

Links between scans and rows or cells, notes on scans, brightness or contrast, text
recognition, thumbnails, a separate viewer window, websites, DjVu, and a remembered
position for each table. Only the last position is remembered.

## Impact

- New capability: `scan-viewer`.
- New code in `src/voix/`; the window gains a divider and layout buttons.
- No change to tables, stored records or export. The last position is an ordinary
  setting on this computer.
- Scans are only read: never changed, copied, moved or uploaded.
- No CI, build or release change.
- Related issue: 6.

## Approval covers

- The scope above, and the format list: JPEG, PNG, TIFF (also with several pages), BMP
  and WebP. The installed Qt reads all of them.
- If PDF is approved: moving PDF into the first release and downloading pypdfium2.
