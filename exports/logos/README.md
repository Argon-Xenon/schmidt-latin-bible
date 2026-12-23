# Biblia Sacra Evangelica — Logos Personal Book

`Biblia_Sacra_Evangelica_Logos_PB.docx` is a Logos Bible Software **Personal Book**
of *Biblia Sacra Evangelica* (BSE), the Oratio Press reader's edition of
Sebastian Schmidt's Latin Bible (Strasbourg, 1708). It is built as a
**Bible**, so once compiled it scrolls in link sets with your other Bibles and
commentaries, and its text can be searched as Bible text.

Personal Books work in **Logos Desktop** (Windows/Mac). They are not available
in the Logos mobile or web apps.

## Install in Logos Desktop

1. Download `Biblia_Sacra_Evangelica_Logos_PB.docx` from this folder.
2. In Logos, open **Tools → Utilities → Personal Books**.
3. Click **Add book**.
4. Fill in the book information:
   - **Title:** `Biblia Sacra Evangelica`
   - **Author:** `Sebastian Schmidt; Conner Walts (ed.)`
   - **Type:** `Bible`
   - **Language:** `Latin`
5. Under **Body**, click **Add file** and choose `Biblia_Sacra_Evangelica_Logos_PB.docx`.
6. Optionally, under **Cover**, add a cover image (for example the BSE cover art).
7. Click **Build book**. When the build finishes, the book opens (or find it in
   your Library by searching for *Biblia Sacra Evangelica*).

If you rebuild the `.docx` later, open the same Personal Book entry and click
**Build book** again to update it.

## What is in the book

- Front matter: title page, copyright page (ISBN 978-1-934328-36-1, Fort Wayne, IN,
  CC BY 4.0), and the Editor's Note.
- All 80 books: Old Testament, *Libri Apocryphi Veteris Testamenti*, and New Testament.
- Every verse carries a Bible milestone, and the Scripture text is marked as
  Bible text. Book titles, chapter headings, Schmidt's chapter summaries,
  section headings, Psalm/Sirach superscriptions, verse numbers, epistle
  subscriptions, and footnotes are kept outside the Bible text.
- **Heading 1** marks each book and **Heading 2** marks each chapter
  (`Caput N`, or `Psalmus N` in the Psalms), which gives Logos its table of contents.
- BSE typography is preserved: declined *Dominus*/*Deus* for the Tetragrammaton
  in small caps, Schmidt's supplied words in italics, italic chapter summaries
  and superscriptions, bold italic section headings, and indented poetry lines.
- The 12 USFM footnotes (Hebrew/Greek glosses and the note on Joshua 21:36–37)
  are real Word footnotes, which Logos shows as pop-up notes.

## Notes on references (Apocrypha and versification)

- **Letter of Jeremiah:** the standard Logos Bible datatype treats this book as
  Baruch chapter 6, so its milestones use chapter 6
  (`[[@Bible:Letter of Jeremiah 6:1]]` … `6:73`). The printed chapter heading
  still reads *Caput 1*, as in BSE.
- **Verses not in the standard Logos “Bible” datatype:** BSE follows English
  numbering, but the standard datatype splits or omits a few verses. Those
  verses use a versification that contains them, in Logos's numeric milestone
  form:
  - Tobit 7:17, 7:18, 11:19, 13:18 → `[[@bible+kjv.40.C.V]]`
  - Sirach 28:24, 28:25, 36:14, 36:15, 41:23, 41:24, 43:17 → `[[@bible+web.44.C.V]]`

  (Checked against the Logos wiki *Bible Verse Maps*.)

## Rebuilding

From the repository root (requires Python 3 and `python-docx`):

```sh
python3 scripts/build_logos_pb.py
```

The script reads `text/usfm/00-FRT.usfm` and `01-GEN.usfm` … `80-REV.usfm`,
writes this `.docx`, and validates it (80 books, one milestone per source verse,
balanced Bible text fields, all footnotes present, no leftover USFM markers).
Use `--validate-only` to re-check an existing file.
