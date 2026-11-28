# Current features

**Baseline:** pushed default branch at `ac8e9de0258a0cc418530b3dfd06cf3c47351c17`, reviewed 2026-11-28.
The founder reports that the test build is used for personal archival indexing.
The inventory below describes source-code capabilities, not independently
verified packaged behavior. See [known issues](known-issues.md) for gaps.

| Area | Existing implementation |
| --- | --- |
| Voice input | Microphone start/stop, keyboard toggles, live text preview, silence/timeout-based final transcription and insertion into the selected cell |
| Recognition | Local Faster Whisper, Tiny/Base/Small/Medium/Large/Turbo model choices, CPU or CUDA selection, default Russian plus auto/Ukrainian/Polish/English/German options |
| Speech processing | Energy-based silence detection, intended Silero VAD trimming, suspicious-output retry and hallucination/outro filtering; VAD is reported broken |
| Table editing | Editable cells and headers, row/column insertion and deletion, resizing, drag/reorder, copy/cut/paste, undo, find/replace and sorting via tksheet bindings |
| Templates | Create/manage/switch named templates, each with column IDs, mappings, widths and its own CSV data; default church-record columns |
| Cell behavior | Configurable append columns versus replacement, mapped date fields, name cleanup for specific headers and optional punctuation removal |
| Glossaries | Global named term lists, term editing, multiple lists mapped to template column IDs, fuzzy and phonetic correction and multi-token matching |
| Date handling | Numeric and Russian month-name parsing into DD.MM.YYYY; historical-year assumptions are unsafe |
| Numbering | Automatic numbering, including name-based male/female numbering heuristics |
| Preferences | Language/model selection, speed mode, autosave interval, UI scaling, VAD and glossary strictness, punctuation settings; propagation is unreliable |
| Storage | Local CSV per template and JSON settings, templates and glossaries; periodic autosave and save on exit |
| Export | CSV with UTF-8 BOM and attempted XLSX export; CSV fallback if Excel writer is unavailable |
| UI | Tkinter desktop window, dark styling, preview/status area and settings, template and glossary dialogs; console may also open |

## Current workflow

1. Open or configure a table/template for the record collection.
2. Create glossary lists and map them to relevant columns.
3. Select a cell, enable listening and dictate the field.
4. Review the inserted value, correct manually as needed, select the next cell.
5. Save through the existing autosave/exit path or export the table.

No verified automatic next-cell workflow, bulk spreadsheet import, adaptive
glossary learning or autocomplete is established by this baseline.
Model downloads can be required at startup; this is not a verified offline
installation.

## Source references

- [Main application](../src/geneograph_voix/SpeechSheetApp.py)
- [Startup](../src/geneograph_voix/main.py)
- [Recognition](../src/geneograph_voix/Models/Transcription.py)
- [Glossary correction](../src/geneograph_voix/Models/GlossaryCorrection.py)
- [Glossary lists](../src/geneograph_voix/Models/GlossaryLists.py)
- [Dialogs](../src/geneograph_voix/Views/)
