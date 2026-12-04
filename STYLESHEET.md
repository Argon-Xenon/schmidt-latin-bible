# Stylesheet

Editorial rules for the Oratio Press reader's edition of Sebastian Schmidt's *Biblia Sacra* (Argentorati: Spoor, 1708).

The body of this file is Rev. Joshua Hayes's style guide of 3 May 2023, in his wording. That guide is the fullest stylesheet from the Lutheran Latin Bible project. The untouched file is [`reference/README-hayes-2023-05-03.md`](reference/README-hayes-2023-05-03.md). An earlier public copy, from 2 February 2022, is [`reference/gitlab/README.md`](reference/gitlab/README.md).

Where a later decision conflicts with the 3 May 2023 guide, the later decision is the rule, and the change is marked in place. The 2023 file's unfinished sketch of Schmidt, its publication timeline, and its placeholder editor address are not rules and are not carried forward here.

## Decisions that override the 3 May 2023 guide

Confirmed by Conner Walts on 3 December 2026, unless another date is given.

1. **Proper names and places** keep Schmidt's spelling. Do not replace them with the spellings of the *Nova Vulgata*. Joshua Hayes had already said this on 22 November 2022.
2. **Use ordinary u and v** (*Verbum*, *apud*): **u** for the vowel, **v** for the consonant. The guide's rule "Use 'V' never 'U'" is withdrawn. As before, use **I** and **i**, and never **J** or **j**. The surviving Titus sample already writes ordinary u and v (*servus*, *vero*); the withdrawn sentence did not match that sample.

These further rules from the email record also stand:

- Use the **1708** edition, and apply the **Errata / Corrigenda** printed at the back.
- **Punctuation** follows the *Nova Vulgata*. In August 2024 Conner Walts reminded Andrew Richard that punctuation is based on the *Nova Vulgata*, and not on the New King James Version. The 3 May 2023 guide named both. The New King James Version is not a punctuation authority. Italic sense-words are a separate matter, and still follow the New King James practice of italics.
- **Do not normalize syncopated forms.** Keep *abiit*, not *abivit*. When unsure, leave an editor note in {braces}.
- **Do not capitalize *caelum*.**

## Copy-text

The textual basis is the second, corrected edition: *Biblia Sacra* (Argentorati: Spoor), 1708 (*Editio secunda priori emendatior*). The first publication, 1696/97, is not the copy-text.

Apply the Errata / Corrigenda printed at the back of the 1708 volume. Transcribe that list in `errata/` and carry the corrections into `text/edited/`. Leave the raw OCR in `text/ocr/` uncorrected.

## Published for reading

Schmidt himself included chapter summaries and a small selection of cross references, but his edition was not what we would consider a study Bible. Although it is historically informative to know what Schmidt considered an important cross reference, our edition will not include these. There are plenty of modern, more complete cross reference systems available. The goal of this project is not to produce a study Bible but a reading Bible.

Chapter summaries are useful for reference but clutter the reading experience. We also reiterate here the advice of Johann Gerhard, that readers should create chapter summaries of the Bible for themselves. Therefore we also omit Schmidt's brief chapter summaries.

That said, the paragraph divisions in this edition will follow Schmidt's chapter divisions. So, e.g., if Schmidt divided a chapter into three parts, our edition will be printed with three corresponding paragraph divisions. In this way his division of the text is retained.

## General

The general goal is to produce an edition fluid for reading similar to the TBS Greek New Testament or other "Reader's Edition" or "paragraph" Bibles.

The sample page image from the 2022–23 repository is [`reference/gitlab/sample.jpg`](reference/gitlab/sample.jpg). It is reference only. John and Titus in that repository will be redone from scratch under this stylesheet.

## Notes for the editor

Leave any notes for the editor inside {brackets}. E.g.:

`{I'm not sure where this quotation should end.}`

The same braces are used when a syncopated form, a proper name, or any other reading is uncertain. Do not resolve that uncertainty by silent normalization.

## Orthography

- If in doubt, consult completed files, or leave an editor note in {braces}. The 3 May 2023 guide said to email the editor at a placeholder address. That address is not in use.
- Ignore any accent marks in Schmidt's edition.
- Use ordinary **u** and **v**, as in *Verbum* and *apud*. **Decision of 3 December 2026.** The 3 May 2023 sentence "Use 'V' never 'U'" is withdrawn.
- Use **I** and **i**, never **J** or **j**.
- Proper names and place names keep Schmidt's spelling. Do not substitute the *Nova Vulgata*. **Hayes, 22 November 2022; confirmed 3 December 2026.**
- Do not normalize syncopated forms. Keep *abiit*, not *abivit*. When unsure, leave an editor note in {braces}.
- For other words, be guided by the orthography of the *Oxford Latin Dictionary* or at least *Lewis and Short*. The dictionary does not override Schmidt's proper names or his syncopated forms. Most of Schmidt's orthography is fine. Common corrections include:
  - ***caelum*** not *coelum*. Do not capitalize *caelum*.
  - ***cum*** not *quum*
  - ***femina*** not *foemina*
  - ***oboedire*** not *obedire*
  - ***tamquam*** not *tanquam*
  - words such as ***sumpsit*** not *sumsit*
  - ***caritas*** not *charitas*

## Capitalization

Paragraphs should begin with a capital letter, but most sentences will not. An exception would be the beginning of a quotation.

Schmidt capitalized divine pronouns. Retain what he did in this regard. E.g., Gen. 9:13:

`"Arcum Meum dabo in nube ut sit in signum foederis inter Me et inter terram."`

Do not capitalize *caelum*.

## Drop caps

Schmidt's edition over uses drop caps for all divine names. Capitalize only the first letter. E.g., `Deus` not `DEUS`. Mark any potential exceptions for the editor inside {}s.

## Punctuation

The punctuation in Schmidt's edition is rather haphazard and cluttered. Aim to punctuate as you would expect from a modern edition, letting the *Nova Vulgata* be your guide. **You must have your eye on the *Nova Vulgata* as you transcribe to be guided by its punctuation.**

The *Nova Vulgata* is published at <https://www.vatican.va/archive/bible/nova_vulgata/documents/nova-vulgata_index_lt.html>.

The 3 May 2023 guide also named the New King James Version as a guide to punctuation. That does not stand. In August 2024 Conner Walts reminded Andrew Richard that punctuation follows the *Nova Vulgata*, not the New King James Version. **Confirmed 3 December 2026.**

Use quotation marks for direct speech. If in doubt, consult the *Nova Vulgata*.

## Paragraphs

Use Schmidt's chapter divisions for paragraphs. So, if he says that a chapter has four parts, break the text up into four paragraphs accordingly. In Markdown, a paragraph break is indicated by a blank line.

## Cross references

Omit these.

## Sense words

Schmidt places italic words inside parentheses which are helpful to complete the sense but not strictly in the original text. Sometimes these border on commentary. This edition will omit the parentheses and leave these words in italics, following the style of the *New King James*. For example, Genesis 1:2 becomes:

`Terra nimirum facta est vasta et inanis et tenebrae *fuerunt* super faciebus abyssi...`

The 3 May 2023 guide printed *uasta*, under the withdrawn "V never U" rule. With ordinary u and v the word is *vasta*. The italics are unchanged. The New King James Version is the model for this italic only. It is not a model for punctuation.
