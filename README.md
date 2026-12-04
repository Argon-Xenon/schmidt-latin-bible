# Schmidt, *Biblia Sacra* — reader's edition

A plain-text Markdown reader's edition of Sebastian Schmidt's Latin Bible, *Biblia Sacra*, for Oratio Press.

This restarts the Lutheran Latin Bible project of 2022–23, led by Rev. Joshua Hayes with Rev. Andrew Richard. The public copy of that work is at <https://gitlab.com/walts264/lutheran-latin-bible>. Files kept from it, and Hayes's stylesheet of 3 May 2023, are in [`reference/`](reference/README.md). They are reference only. John and Titus will be edited again from scratch, and nothing from that project is carried into `text/edited/`.

## Aim

Digitize the 1708 text and edit it into an uncluttered reader's edition: a reading Bible, not a study Bible. Schmidt's chapter summaries and cross references are omitted. His division of each chapter into parts is kept, as paragraph breaks. The full rules are in [`STYLESHEET.md`](STYLESHEET.md).

## Source edition

The copy-text is the second, corrected edition:

Sebastian Schmidt, *Biblia Sacra, sive Testamentum Vetus et Novum, ex linguis originalibus in linguam Latinam translatum* (Argentorati: sumptibus Ioh. Friderici Spoor, 1708). The edition statement is *Editio secunda priori emendatior*. The first publication was 1696/97.

Apply the Errata / Corrigenda printed at the back of the 1708 volume. Transcribe them in [`errata/`](errata/README.md) and carry them into the edited text.

Scan sources are listed in [`docs/sources.md`](docs/sources.md). The PDFs live in the Oratio Press OneDrive project folder. They are not stored in git.

## Workflow

1. **OCR** the whole 1708 text into `text/ocr/`. This layer is diplomatic: the scan's wording, before the stylesheet.
2. **Edit** that text into `text/edited/`, one book at a time, under [`STYLESHEET.md`](STYLESHEET.md), including the 1708 errata.
3. **Review** the edited book against the scan and the stylesheet.

Plain text comes first. Layout for print and for digital reading comes later. Markdown is the working form because it stays easy to correct and to export.

Verse-number markup is not fixed by the stylesheet. The two GitLab samples of the same Titus passage disagree (`\marginpar{n}` in `sample/sample.md`, and `1:1` at the start of the line in `NT/17-Titus.md`). Choose the markup at the start of editing, and record it in the stylesheet. Until then, do not treat either sample as the pattern.

## Repository layout

```
STYLESHEET.md          editorial rules
docs/sources.md        where the scans live
errata/                transcription of the 1708 Corrigenda
text/ocr/OT/           raw diplomatic OCR, Old Testament
text/ocr/NT/           raw diplomatic OCR, New Testament
text/edited/OT/        reader's edition, Old Testament
text/edited/NT/        reader's edition, New Testament
reference/             2022–23 files, not part of the edition
```

`text/edited/` stays empty of biblical text until a book is edited from the 1708 scan under the current stylesheet.

## File names

One book per file, named `NN-Book.md`, inside the testament directory for that stage (`text/ocr/` or `text/edited/`).

- `NN` is two digits, starting at `01`, in book order.
- `Book` is the English name, with no spaces and no extra hyphen. The hyphen only separates the number from the name.
- The same file name is used in `text/ocr/` and in `text/edited/`.

Hayes's New Testament numbering is the usual twenty-seven-book order. John is `04-John.md`. Titus is `17-Titus.md`.

| File | Book | File | Book |
| --- | --- | --- | --- |
| `01-Matthew.md` | Matthew | `15-1Timothy.md` | 1 Timothy |
| `02-Mark.md` | Mark | `16-2Timothy.md` | 2 Timothy |
| `03-Luke.md` | Luke | `17-Titus.md` | Titus |
| `04-John.md` | John | `18-Philemon.md` | Philemon |
| `05-Acts.md` | Acts | `19-Hebrews.md` | Hebrews |
| `06-Romans.md` | Romans | `20-James.md` | James |
| `07-1Corinthians.md` | 1 Corinthians | `21-1Peter.md` | 1 Peter |
| `08-2Corinthians.md` | 2 Corinthians | `22-2Peter.md` | 2 Peter |
| `09-Galatians.md` | Galatians | `23-1John.md` | 1 John |
| `10-Ephesians.md` | Ephesians | `24-2John.md` | 2 John |
| `11-Philippians.md` | Philippians | `25-3John.md` | 3 John |
| `12-Colossians.md` | Colossians | `26-Jude.md` | Jude |
| `13-1Thessalonians.md` | 1 Thessalonians | `27-Revelation.md` | Revelation |
| `14-2Thessalonians.md` | 2 Thessalonians | | |

Old Testament file names follow the same pattern, in the usual Hebrew-canon order. Check that sequence against the 1708 contents before adding the first Old Testament file. If the volume's order differs, follow the volume and update this list.

| File | Book | File | Book |
| --- | --- | --- | --- |
| `01-Genesis.md` | Genesis | `21-Ecclesiastes.md` | Ecclesiastes |
| `02-Exodus.md` | Exodus | `22-SongofSongs.md` | Song of Songs |
| `03-Leviticus.md` | Leviticus | `23-Isaiah.md` | Isaiah |
| `04-Numbers.md` | Numbers | `24-Jeremiah.md` | Jeremiah |
| `05-Deuteronomy.md` | Deuteronomy | `25-Lamentations.md` | Lamentations |
| `06-Joshua.md` | Joshua | `26-Ezekiel.md` | Ezekiel |
| `07-Judges.md` | Judges | `27-Daniel.md` | Daniel |
| `08-Ruth.md` | Ruth | `28-Hosea.md` | Hosea |
| `09-1Samuel.md` | 1 Samuel | `29-Joel.md` | Joel |
| `10-2Samuel.md` | 2 Samuel | `30-Amos.md` | Amos |
| `11-1Kings.md` | 1 Kings | `31-Obadiah.md` | Obadiah |
| `12-2Kings.md` | 2 Kings | `32-Jonah.md` | Jonah |
| `13-1Chronicles.md` | 1 Chronicles | `33-Micah.md` | Micah |
| `14-2Chronicles.md` | 2 Chronicles | `34-Nahum.md` | Nahum |
| `15-Ezra.md` | Ezra | `35-Habakkuk.md` | Habakkuk |
| `16-Nehemiah.md` | Nehemiah | `36-Zephaniah.md` | Zephaniah |
| `17-Esther.md` | Esther | `37-Haggai.md` | Haggai |
| `18-Job.md` | Job | `38-Zechariah.md` | Zechariah |
| `19-Psalms.md` | Psalms | `39-Malachi.md` | Malachi |
| `20-Proverbs.md` | Proverbs | | |

The 1708 edition also prints *Libri Apocryphi (dicti) Veteris Testamenti*. Those books do not yet have file names. Do not number them in the Old Testament sequence above until that is decided.

## Credits

- **Sebastian Schmidt** (1617–1696), *Biblia Sacra* (Argentorati: Spoor, 1708), the text of this edition.
- **Rev. Joshua Hayes**, who led the 2022–23 project and wrote the style guide, including the fullest form of 3 May 2023.
- **Rev. Andrew Richard**, collaborator on that project.
- **Conner Walts**, for Oratio Press, who restarted the work and confirmed the editorial decisions of 3 December 2026 recorded in the stylesheet. In August 2024 he reminded Richard that punctuation follows the *Nova Vulgata*.

The earlier public repository, fetched for `reference/gitlab/`, is <https://gitlab.com/walts264/lutheran-latin-bible> (default branch `main` at `e522177e90e5d61b0c44fed4556e914bd6781d82`, 2 February 2022).
