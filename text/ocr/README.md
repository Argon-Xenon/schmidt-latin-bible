# OCR v1 — Schmidt, *Biblia Sacra* (1708)

Diplomatic OCR of the whole 1708 volume, tagged `v1.0-ocr`. This is the first complete text in the repository. It is not yet the reader's edition: spelling and punctuation have not been updated to the Nova Vulgata or to [`STYLESHEET.md`](../../STYLESHEET.md), except as noted below.

## Source scan

Sebastian Schmidt, *Biblia Sacra, sive Testamentum Vetus et Novum, ex linguis originalibus in linguam Latinam translatum*, Argentorati: Spoor, 1708 (*Editio secunda priori emendatior*).

The copy-text is the SLUB Dresden digitisation, record id 345528360, URN `urn:nbn:de:bsz:14-db-id3455283600`, public domain. Viewer: <https://sachsen.digital/werk/52614/1>. See [`docs/sources.md`](../../docs/sources.md). Scans and page-level OCR JSON are not stored in git.

Physical pages 3–1762 of that scan are the text (Praefatio through Revelation, plus the Corrigenda on phys 1763, which is transcribed rather than printed here as running text).

## Method

1. Tesseract 5.5.0 with the `lat` model produced a first draft of each page.
2. Gemini 3.8 Flash (`gemini-3.8-flash`) corrected that draft against the page image.
3. A deterministic build (`scripts/build_all.py`) assembled the pages into these book files: hyphenated words rejoined, chapter heads normalised, and `cæc`/`cæl` mapped to `cœc`/`cœl` where the page has œ.
4. On 78 pages the model read the long s (ſ) as `f`. Those pages were run again and then merged with the first pass, with doubtful words checked against the page image (`scripts/merge_redo.py`, `scripts/arbitrate_redo.py`).
5. The 1708 Corrigenda were applied as a rebuild-safe patch step (`scripts/corrigenda_patches.py`).

Rebuild from the book files alone is not possible: the page images and page JSONs are kept off-repo. The scripts here document the pipeline and will work only when those intermediates are present.

## Layout

| Folder | Contents |
| --- | --- |
| `front/` | Praefatio and front matter |
| `OT/` | Old Testament, 01–39, in the usual Hebrew-canon order |
| `Apocrypha/` | The 14 apocryphal books as printed by Schmidt, with a prooemium |
| `NT/` | New Testament, title page then 01–27 |

One book per file, named `NN-Book.md`. Compound English names keep an extra hyphen (`10-2-Samuel.md`, `15-1-Timothy.md`, `22-Song-of-Songs.md`).

The text is about 721,000 words across 83 book files.

## Corrigenda

The printed errata (phys 1763) are transcribed in [`errata/corrigenda_entries.md`](../../errata/corrigenda_entries.md). Every entry is logged, with before and after text, in [`errata/corrigenda_applied.md`](../../errata/corrigenda_applied.md).

Of 108 entries: 91 were applied in these files, 7 already read as the errata prescribe, and 10 could not be placed (wrong verse number, or more than one possible site) and were left unchanged:

Deut 19:5, Deut 22:3, 1 Sam 2:25, 1 Sam 13:6, Ps 12:5, Ps 63:33, Sir 11:10, Matt 20:23, Luke 16:11, Acts 14:23.

## Known anomalies

These are Schmidt's own printing, not OCR faults, and are left as they stand:

- Matthew 15:2 is printed twice.
- Isaiah 37:19 is numbered “17”.
- Ephesians 6:24 is numbered “23”.
- Psalm 137:7 is numbered “6”.
- Jeremiah 31:17 is skipped at a page break.
- John 1 has 52 verses (Schmidt splits 50–51).
- Chapter divisions follow the Hebrew Bible, so Joel has 4 chapters and Malachi 3.

A few OCR uncertainties remain: about 48 commas and colons where the two Gemini passes disagreed were not checked against the scan, and a handful of words rest on a partial view of the page (`ginquitatis` at Jer 4:16, also `feriore` and `consideant`).
