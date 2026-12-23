#!/usr/bin/env python3
"""Build a Logos Bible Software Personal Book (.docx, Type: Bible) of
*Biblia Sacra Evangelica* (BSE) from the USFM files in text/usfm/.

Usage (from the repository root):
    python3 scripts/build_logos_pb.py
    python3 scripts/build_logos_pb.py --validate-only

Output:
    exports/logos/Biblia_Sacra_Evangelica_Logos_PB.docx

Logos Personal Book conventions used (Type = Bible):
  * Every verse begins with a Bible milestone, e.g. [[@Bible:Genesis 1:1]].
  * Scripture text is wrapped in {{field-on:bible}} ... {{field-off:bible}};
    book titles, chapter numbers, chapter summaries, section headings,
    superscriptions, verse numbers, subscriptions and footnotes stay outside.
  * Heading 1 = books (and the front-matter sections), Heading 2 = chapters,
    so Logos builds the table of contents automatically.
  * USFM footnotes become real Word footnotes (Logos shows them as pop-ups).

BSE typography:
  \\nd ... \\nd*   -> small caps (declined DOMINUS / DEUS for the Tetragrammaton)
  \\add ... \\add* -> italics (words supplied by Schmidt)
  \\it ... \\it*   -> italics
  \\bd ... \\bd*   -> bold
  \\cd               -> italic chapter summary
  \\s1               -> bold italic section heading
  \\d                -> italic superscription (Psalms, Sirach)
  \\q1 / \\q2         -> indented poetry lines
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys
import zipfile
from collections import Counter, OrderedDict

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
USFM_DIR = os.path.join(REPO, "text", "usfm")
OUT_PATH = os.path.join(REPO, "exports", "logos", "Biblia_Sacra_Evangelica_Logos_PB.docx")

ISBN = "978-1-934328-36-1"

# USFM book code -> Logos Bible datatype book name (Logos "Bible" datatype).
LOGOS_NAMES = OrderedDict([
    ("GEN", "Genesis"), ("EXO", "Exodus"), ("LEV", "Leviticus"), ("NUM", "Numbers"),
    ("DEU", "Deuteronomy"), ("JOS", "Joshua"), ("JDG", "Judges"), ("RUT", "Ruth"),
    ("1SA", "1 Samuel"), ("2SA", "2 Samuel"), ("1KI", "1 Kings"), ("2KI", "2 Kings"),
    ("1CH", "1 Chronicles"), ("2CH", "2 Chronicles"), ("EZR", "Ezra"), ("NEH", "Nehemiah"),
    ("EST", "Esther"), ("JOB", "Job"), ("PSA", "Psalm"), ("PRO", "Proverbs"),
    ("ECC", "Ecclesiastes"), ("SNG", "Song of Solomon"), ("ISA", "Isaiah"),
    ("JER", "Jeremiah"), ("LAM", "Lamentations"), ("EZK", "Ezekiel"), ("DAN", "Daniel"),
    ("HOS", "Hosea"), ("JOL", "Joel"), ("AMO", "Amos"), ("OBA", "Obadiah"), ("JON", "Jonah"),
    ("MIC", "Micah"), ("NAM", "Nahum"), ("HAB", "Habakkuk"), ("ZEP", "Zephaniah"),
    ("HAG", "Haggai"), ("ZEC", "Zechariah"), ("MAL", "Malachi"),
    ("TOB", "Tobit"), ("JDT", "Judith"), ("ESG", "Additions to Esther"),
    ("WIS", "Wisdom of Solomon"), ("SIR", "Sirach"), ("BAR", "Baruch"),
    ("LJE", "Letter of Jeremiah"), ("S3Y", "Song of Three Youths"), ("SUS", "Susanna"),
    ("BEL", "Bel and the Dragon"), ("1MA", "1 Maccabees"), ("2MA", "2 Maccabees"),
    ("3MA", "3 Maccabees"), ("MAN", "Prayer of Manasseh"),
    ("MAT", "Matthew"), ("MRK", "Mark"), ("LUK", "Luke"), ("JHN", "John"), ("ACT", "Acts"),
    ("ROM", "Romans"), ("1CO", "1 Corinthians"), ("2CO", "2 Corinthians"),
    ("GAL", "Galatians"), ("EPH", "Ephesians"), ("PHP", "Philippians"),
    ("COL", "Colossians"), ("1TH", "1 Thessalonians"), ("2TH", "2 Thessalonians"),
    ("1TI", "1 Timothy"), ("2TI", "2 Timothy"), ("TIT", "Titus"), ("PHM", "Philemon"),
    ("HEB", "Hebrews"), ("JAS", "James"), ("1PE", "1 Peter"), ("2PE", "2 Peter"),
    ("1JN", "1 John"), ("2JN", "2 John"), ("3JN", "3 John"), ("JUD", "Jude"),
    ("REV", "Revelation"),
])

# Logos internal book numbers (community.logos.com/wiki/personal-books/logos-bible-book-names).
LOGOS_IDS = {
    "GEN": 1, "EXO": 2, "LEV": 3, "NUM": 4, "DEU": 5, "JOS": 6, "JDG": 7, "RUT": 8,
    "1SA": 9, "2SA": 10, "1KI": 11, "2KI": 12, "1CH": 13, "2CH": 14, "EZR": 15, "NEH": 16,
    "EST": 17, "JOB": 18, "PSA": 19, "PRO": 20, "ECC": 21, "SNG": 22, "ISA": 23, "JER": 24,
    "LAM": 25, "EZK": 26, "DAN": 27, "HOS": 28, "JOL": 29, "AMO": 30, "OBA": 31, "JON": 32,
    "MIC": 33, "NAM": 34, "HAB": 35, "ZEP": 36, "HAG": 37, "ZEC": 38, "MAL": 39,
    "TOB": 40, "JDT": 41, "ESG": 42, "WIS": 43, "SIR": 44, "BAR": 45, "LJE": 46, "S3Y": 47,
    "SUS": 48, "BEL": 49, "1MA": 50, "2MA": 51, "MAN": 53, "3MA": 55,
    "MAT": 61, "MRK": 62, "LUK": 63, "JHN": 64, "ACT": 65, "ROM": 66, "1CO": 67, "2CO": 68,
    "GAL": 69, "EPH": 70, "PHP": 71, "COL": 72, "1TH": 73, "2TH": 74, "1TI": 75, "2TI": 76,
    "TIT": 77, "PHM": 78, "HEB": 79, "JAS": 80, "1PE": 81, "2PE": 82, "1JN": 83, "2JN": 84,
    "3JN": 85, "JUD": 86, "REV": 87,
}

# Verses that the standard Logos "Bible" datatype does not contain under BSE's
# (English) numbering, mapped to a versification datatype that does contain them.
# Source: Logos wiki "Bible Verse Maps" (archived 2024-02-26).
SPECIAL_VERSE_DATATYPES = {
    ("TOB", 7, 17): "kjv", ("TOB", 7, 18): "kjv",
    ("TOB", 11, 19): "kjv", ("TOB", 13, 18): "kjv",
    ("SIR", 28, 24): "web", ("SIR", 28, 25): "web",
    ("SIR", 36, 14): "web", ("SIR", 36, 15): "web",
    ("SIR", 41, 23): "web", ("SIR", 41, 24): "web",
    ("SIR", 43, 17): "web",
}
# The standard "Bible" datatype treats the Letter of Jeremiah as Baruch 6, so its
# single chapter is chapter 6 in Logos.
CHAPTER_OVERRIDES = {"LJE": {1: 6}}

FIELD_ON = "{{field-on:bible}}"
FIELD_OFF = "{{field-off:bible}}"

MARKER_RE = re.compile(r"\\(\+?[A-Za-z0-9]+\*?)")

KNOWN_MARKERS = {
    # file / metadata
    "id", "ide", "h", "toc1", "toc2", "toc3", "mt1", "mt2",
    # structure
    "c", "v",
    # front matter
    "is1", "ip", "ili1", "ili2", "ib",
    # headings / summaries
    "cd", "s1", "d",
    # paragraphs
    "p", "m", "pi1", "nb", "mi", "b", "q1", "q2", "pc", "li1",
    # character styles
    "add", "add*", "+add", "+add*", "nd", "nd*", "+nd", "+nd*", "it", "it*", "bd", "bd*",
    # footnotes
    "f", "f*", "fr", "ft",
}


def milestone(code: str, chapter: int, verse: int) -> str:
    ch = CHAPTER_OVERRIDES.get(code, {}).get(chapter, chapter)
    dt = SPECIAL_VERSE_DATATYPES.get((code, chapter, verse))
    if dt:
        # Numeric internal form, so the milestone does not depend on how Logos
        # parses "+" datatype suffixes together with book names.
        return f"[[@bible+{dt}.{LOGOS_IDS[code]}.{ch}.{verse}]]"
    return f"[[@Bible:{LOGOS_NAMES[code]} {ch}:{verse}]]"


class Footnotes:
    """Collects footnotes and writes word/footnotes.xml."""

    def __init__(self):
        self.notes = []  # list of list of (text, styles)

    def add(self, runs) -> int:
        self.notes.append(runs)
        return len(self.notes) + 1  # ids 0 and 1 are reserved for separators

    def xml(self) -> bytes:
        W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        nsmap = {"w": W}
        root = etree.Element("{%s}footnotes" % W, nsmap=nsmap)

        def sep(fid, kind, tag):
            fn = etree.SubElement(root, "{%s}footnote" % W)
            fn.set("{%s}type" % W, kind)
            fn.set("{%s}id" % W, str(fid))
            p = etree.SubElement(fn, "{%s}p" % W)
            r = etree.SubElement(p, "{%s}r" % W)
            etree.SubElement(r, "{%s}%s" % (W, tag))

        sep(0, "separator", "separator")
        sep(1, "continuationSeparator", "continuationSeparator")
        for i, runs in enumerate(self.notes):
            fn = etree.SubElement(root, "{%s}footnote" % W)
            fn.set("{%s}id" % W, str(i + 2))
            p = etree.SubElement(fn, "{%s}p" % W)
            ppr = etree.SubElement(p, "{%s}pPr" % W)
            st = etree.SubElement(ppr, "{%s}pStyle" % W)
            st.set("{%s}val" % W, "FootnoteText")
            r = etree.SubElement(p, "{%s}r" % W)
            rpr = etree.SubElement(r, "{%s}rPr" % W)
            rs = etree.SubElement(rpr, "{%s}rStyle" % W)
            rs.set("{%s}val" % W, "FootnoteReference")
            etree.SubElement(r, "{%s}footnoteRef" % W)
            r = etree.SubElement(p, "{%s}r" % W)
            t = etree.SubElement(r, "{%s}t" % W)
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            t.text = " "
            for text, styles in runs:
                r = etree.SubElement(p, "{%s}r" % W)
                if styles:
                    rpr = etree.SubElement(r, "{%s}rPr" % W)
                    if "i" in styles:
                        etree.SubElement(rpr, "{%s}i" % W)
                    if "sc" in styles:
                        etree.SubElement(rpr, "{%s}smallCaps" % W)
                    if "b" in styles:
                        etree.SubElement(rpr, "{%s}b" % W)
                t = etree.SubElement(r, "{%s}t" % W)
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                t.text = text
        return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def ensure_footnote_styles(doc):
    styles = doc.styles.element
    ids = {s.get(qn("w:styleId")) for s in styles.findall(qn("w:style"))}
    if "FootnoteText" not in ids:
        s = OxmlElement("w:style")
        s.set(qn("w:type"), "paragraph")
        s.set(qn("w:styleId"), "FootnoteText")
        n = OxmlElement("w:name"); n.set(qn("w:val"), "footnote text"); s.append(n)
        b = OxmlElement("w:basedOn"); b.set(qn("w:val"), "Normal"); s.append(b)
        rpr = OxmlElement("w:rPr")
        for tag in ("w:sz", "w:szCs"):
            e = OxmlElement(tag); e.set(qn("w:val"), "20"); rpr.append(e)
        s.append(rpr)
        styles.append(s)
    if "FootnoteReference" not in ids:
        s = OxmlElement("w:style")
        s.set(qn("w:type"), "character")
        s.set(qn("w:styleId"), "FootnoteReference")
        n = OxmlElement("w:name"); n.set(qn("w:val"), "footnote reference"); s.append(n)
        rpr = OxmlElement("w:rPr")
        va = OxmlElement("w:vertAlign"); va.set(qn("w:val"), "superscript"); rpr.append(va)
        s.append(rpr)
        styles.append(s)


def attach_footnotes(doc, footnotes: Footnotes):
    ensure_footnote_styles(doc)
    part = Part(PackURI("/word/footnotes.xml"),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
                footnotes.xml(), doc.part.package)
    doc.part.relate_to(part, RT.FOOTNOTES)


def add_footnote_reference(paragraph, fid: int):
    r = paragraph.add_run()
    rpr = r._r.get_or_add_rPr()
    rs = OxmlElement("w:rStyle"); rs.set(qn("w:val"), "FootnoteReference"); rpr.append(rs)
    ref = OxmlElement("w:footnoteReference"); ref.set(qn("w:id"), str(fid))
    r._r.append(ref)
    return r


class InlineParser:
    """Turns USFM inline markup into styled runs and footnotes."""

    STYLE_OPEN = {"add": "i", "+add": "i", "it": "i", "nd": "sc", "+nd": "sc", "bd": "b"}
    STYLE_CLOSE = {"add*": "i", "+add*": "i", "it*": "i", "nd*": "sc", "+nd*": "sc", "bd*": "b"}

    def __init__(self, footnotes: Footnotes, unknown: Counter):
        self.footnotes = footnotes
        self.unknown = unknown

    def parse(self, text: str):
        """Return list of ('text', str, frozenset) or ('fn', fid)."""
        out = []
        stack = []
        pos = 0
        in_foot = False
        foot_runs = []
        skip_next_fr = False

        def emit(s):
            if not s:
                return
            item = ("text", s, frozenset(stack))
            (foot_runs if in_foot else out).append(item if in_foot else item)

        for m in MARKER_RE.finditer(text):
            if m.start() < pos:
                continue  # marker skipped deliberately (none expected)
            chunk = text[pos:m.start()]
            mk = m.group(1)
            pos = m.end()
            # In USFM the single space after a marker is a delimiter, not text.
            # (Only opening markers have this delimiter; the space after a closing
            # marker such as \add* or \it* is ordinary text.)
            if not mk.endswith("*") and text[pos:pos + 1] == " ":
                pos += 1
            if mk not in KNOWN_MARKERS:
                self.unknown[mk] += 1
            if in_foot and mk == "fr":
                emit(chunk)
                skip_next_fr = True
                continue
            if skip_next_fr:
                # drop the reference text that follows \fr up to the next marker
                skip_next_fr = False
                chunk = ""
            if mk == "ft":
                emit(chunk)
                continue
            emit(chunk)
            if mk == "f":
                in_foot = True
                foot_runs = []
                # the caller ("+") follows \f; drop it
                mm = re.match(r"\s*\+?\s*", text[pos:])
                pos += mm.end()
            elif mk == "f*":
                in_foot = False
                runs = [(t, st) for (_, t, st) in foot_runs]
                # trim leading space
                if runs:
                    runs[0] = (runs[0][0].lstrip(), runs[0][1])
                out.append(("fn", self.footnotes.add(runs)))
            elif mk in self.STYLE_OPEN:
                stack.append(self.STYLE_OPEN[mk])
            elif mk in self.STYLE_CLOSE:
                st = self.STYLE_CLOSE[mk]
                if st in stack:
                    # remove last occurrence
                    for i in range(len(stack) - 1, -1, -1):
                        if stack[i] == st:
                            del stack[i]
                            break
            # other markers (e.g. paragraph markers never appear inline) ignored
        chunk = text[pos:]
        if not skip_next_fr:
            emit(chunk)
        if stack:
            self.unknown["unclosed-style"] += 1
        return out


class Builder:
    def __init__(self):
        self.doc = Document()
        self.footnotes = Footnotes()
        self.unknown = Counter()
        self.inline = InlineParser(self.footnotes, self.unknown)
        self.stats = Counter()
        self.milestones = []
        self.books = []
        self._setup_styles()
        # paragraph state
        self.para = None
        self.para_kind = None
        self.field_open = False
        self.in_verse = False
        self.pending_space = False

    # ---------- styles ----------
    def _setup_styles(self):
        st = self.doc.styles
        normal = st["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(11)
        rpr = normal.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(a), "Times New Roman")
        normal.paragraph_format.space_after = Pt(2)
        for name, size in (("Heading 1", 20), ("Heading 2", 15), ("Heading 3", 12)):
            h = st[name]
            h.font.name = "Times New Roman"
            h.font.size = Pt(size)
            h.font.color.rgb = RGBColor(0, 0, 0)

    # ---------- low-level paragraph helpers ----------
    def new_para(self, kind, style=None):
        self.close_field()
        p = self.doc.add_paragraph(style=style) if style else self.doc.add_paragraph()
        pf = p.paragraph_format
        if kind == "q1":
            pf.left_indent = Inches(0.25)
        elif kind == "q2":
            pf.left_indent = Inches(0.6)
        elif kind == "pi1":
            pf.left_indent = Inches(0.3)
        elif kind == "ili1":
            pf.left_indent = Inches(0.3); pf.first_line_indent = Inches(-0.2)
        elif kind == "ili2":
            pf.left_indent = Inches(0.6); pf.first_line_indent = Inches(-0.2)
        if kind in ("center", "sig"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.para = p
        self.para_kind = kind
        self.pending_space = False
        return p

    def close_field(self):
        if self.field_open and self.para is not None:
            self.para.add_run(FIELD_OFF)
        self.field_open = False

    def open_field(self):
        if not self.field_open:
            self.para.add_run(FIELD_ON)
            self.field_open = True
            self.pending_space = False

    def styled_run(self, text, styles, extra=None):
        r = self.para.add_run(text)
        if "i" in styles or (extra and extra.get("italic")):
            r.italic = True
        if "b" in styles or (extra and extra.get("bold")):
            r.bold = True
        if "sc" in styles:
            r.font.small_caps = True
        if extra and extra.get("superscript"):
            r.font.superscript = True
        if extra and extra.get("size"):
            r.font.size = Pt(extra["size"])
        return r

    def emit_inline(self, text, scripture, extra=None):
        items = self.inline.parse(text)
        for item in items:
            if item[0] == "fn":
                # footnote reference sits outside the bible text field
                if scripture and self.field_open:
                    self.close_field()
                add_footnote_reference(self.para, item[1])
                self.stats["footnotes"] += 1
                self.pending_space = False
                continue
            _, s, styles = item
            if not s:
                continue
            lead = s[:1].isspace()
            s2 = s
            # Collapse doubled spaces that arise where a supplied-word span ends
            # with a space and a space follows \add* (5 places in the source).
            if self.para.runs and s2[:1] == " ":
                last = next((r.text for r in reversed(self.para.runs) if r.text), "")
                if last.endswith(" "):
                    s2 = s2.lstrip(" ")
            if self.pending_space and not lead and not s2.startswith((" ",)):
                pass
            if self._para_empty():
                s2 = s2.lstrip()
            if not s2:
                continue
            if scripture:
                self.open_field()
            self.styled_run(s2, styles, extra)
        if text[-1:].isspace():
            self.pending_space = True

    def _para_empty(self):
        return not any(r.text for r in self.para.runs)

    def _para_ends_space(self):
        for r in reversed(self.para.runs):
            if r.text:
                return r.text[-1].isspace()
        return True

    # ---------- front matter ----------
    def front_matter(self):
        d = self.doc
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("Biblia Sacra Evangelica"); r.bold = True; r.font.size = Pt(28)
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("Biblia Sacra, sive Testamentum Vetus et Novum, ex linguis originalibus in linguam Latinam translatum")
        r.italic = True; r.font.size = Pt(12)
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run("Translated by ")
        r = p.add_run("Sebastian Schmidt"); r.font.small_caps = True
        p.add_run(" (1617–1696)")
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("From the corrected second edition, "); r.italic = True
        r = p.add_run("Editio secunda priori emendatior"); r.italic = True
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run("Strasbourg, 1708").italic = True

        d.add_heading("Copyright", level=1)
        lines = [
            ("Biblia Sacra Evangelica (BSE)", {"bold": True}),
            ("Biblia Sacra, sive Testamentum Vetus et Novum, ex linguis originalibus in linguam Latinam translatum", {"italic": True}),
            ("Translated by Sebastian Schmidt (1617–1696), Strasbourg, 1708", {}),
            ("An Oratio Press reader’s edition of Sebastian Schmidt’s Latin Bible, prepared from the corrected second edition (Editio secunda priori emendatior): Biblia Sacra, sive Testamentum Vetus et Novum, ex linguis originalibus in linguam Latinam translatum (Argentorati: sumptibus Ioh. Friderici Spoor, 1708).", {}),
            ("Edited by Conner Walts", {}),
            ("Oratio Press reader’s edition", {}),
            (f"ISBN {ISBN} (Hardcover)", {}),
            ("Published by Oratio Press LLC · Fort Wayne, IN", {}),
            ("Latin translation: Sebastian Schmidt (Strasbourg, 1708), Public Domain. Editorial normalization, versification alignment, and formatting © 2026 Oratio Press LLC, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).", {}),
            ("Public repository: https://github.com/Argon-Xenon/schmidt-latin-bible", {}),
        ]
        for text, extra in lines:
            p = d.add_paragraph()
            self.para = p
            self.styled_run(text, frozenset(), extra)

        # Editor's Note from 00-FRT.usfm
        path = os.path.join(USFM_DIR, "00-FRT.usfm")
        for raw in open(path, encoding="utf-8"):
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            m = re.match(r"\\([a-z0-9]+)\*?(?:\s+(.*))?$", line)
            if not m:
                raise ValueError(f"Unparsed front-matter line: {line!r}")
            mk, rest = m.group(1), (m.group(2) or "")
            if mk not in KNOWN_MARKERS:
                self.unknown[mk] += 1
            if mk in ("id", "ide", "h", "toc1", "toc2", "toc3", "mt1"):
                continue
            if mk == "mt2":
                d.add_heading(rest.strip(), level=1)
                self.para = None
            elif mk == "is1":
                d.add_heading(rest.strip(), level=2)
                self.para = None
            elif mk == "ip":
                self.new_para("ip")
                self.emit_inline(rest, scripture=False)
            elif mk in ("ili1", "ili2"):
                self.new_para(mk)
                self.para.add_run("• " if mk == "ili1" else "◦ ")
                self.emit_inline(rest, scripture=False)
            elif mk == "ib":
                self.para = None
            else:
                raise ValueError(f"Unexpected front-matter marker \\{mk}")
        self.para = None

    # ---------- scripture ----------
    def book(self, path):
        fname = os.path.basename(path)
        code = re.match(r"\d+-(\w+)\.usfm", fname).group(1)
        if code not in LOGOS_NAMES:
            raise ValueError(f"No Logos name for {code}")
        chapter = None
        verse = None
        self.in_verse = False
        first_heading_done = False
        pending_kind = None
        lines = open(path, encoding="utf-8").read().split("\n")
        toc1 = None
        for raw in lines:
            line = raw.rstrip()
            if not line.strip():
                continue
            m = re.match(r"\\([a-z0-9]+)\*?(?:\s+(.*))?$", line)
            if not m:
                raise ValueError(f"{fname}: unparsed line {line!r}")
            mk, rest = m.group(1), (m.group(2) or "")
            if mk not in KNOWN_MARKERS:
                self.unknown[mk] += 1
            if mk in ("id", "ide", "h", "toc2", "toc3"):
                continue
            if mk == "toc1":
                toc1 = rest.strip()
                continue
            if mk == "mt1":
                h = self.doc.add_heading(rest.strip(), level=1)
                h.paragraph_format.page_break_before = True
                self.para = None
                self.books.append((code, rest.strip(), toc1))
                if toc1 and toc1.upper() != rest.strip().upper():
                    p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    r = p.add_run(toc1); r.italic = True
                continue
            if mk == "c":
                self.close_field()
                self.in_verse = False
                chapter = int(rest.strip())
                label = f"Psalmus {chapter}" if code == "PSA" else f"Caput {chapter}"
                self.doc.add_heading(label, level=2)
                self.para = None
                self.stats["chapters"] += 1
                continue
            if mk == "is1":
                # Sirach prologue heading (unnumbered introduction, not scripture)
                self.close_field()
                self.in_verse = False
                self.doc.add_heading(rest.strip(), level=2)
                self.para = None
                continue
            if mk == "ip":
                self.close_field()
                self.in_verse = False
                self.new_para("ip")
                self.emit_inline(rest, scripture=False)
                self.close_field()
                continue
            if mk == "cd":
                self.new_para("cd")
                self.emit_inline(rest, scripture=False, extra={"italic": True})
                self.close_field()
                continue
            if mk == "s1":
                self.close_field()
                self.in_verse = False
                self.new_para("s1")
                self.emit_inline(rest, scripture=False, extra={"bold": True, "italic": True})
                self.close_field()
                continue
            if mk == "d":
                self.new_para("d")
                self.para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                self.emit_inline(rest, scripture=False, extra={"italic": True})
                self.close_field()
                continue
            if mk in ("p", "m", "pi1", "nb", "mi", "q1", "q2", "li1"):
                if mk == "m" and rest.strip():
                    # epistle subscription: not scripture
                    self.close_field()
                    self.in_verse = False
                    self.new_para("sub")
                    self.para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    self.emit_inline(rest, scripture=False, extra={"italic": True})
                    self.close_field()
                    continue
                kind = {"nb": "p", "mi": "p", "m": "p", "li1": "pi1"}.get(mk, mk)
                self.new_para(kind)
                if rest.strip():
                    self.emit_inline(rest, scripture=self.in_verse)
                continue
            if mk == "b":
                self.close_field()
                self.para = None
                continue
            if mk == "pc":
                self.close_field()
                self.in_verse = False
                self.new_para("center")
                self.emit_inline(rest, scripture=False, extra={"italic": True})
                continue
            if mk == "v":
                vm = re.match(r"(\d+)\s*(.*)$", rest, re.S)
                if not vm:
                    raise ValueError(f"{fname}: bad verse marker {line!r}")
                verse = int(vm.group(1))
                text = vm.group(2)
                if self.para is None:
                    self.new_para("p")
                # separate from preceding text in the same paragraph
                if not self._para_empty() and not self._para_ends_space():
                    if self.field_open:
                        self.para.runs[-1].text += " " if not self.para.runs[-1].text.endswith(" ") else ""
                    else:
                        self.para.add_run(" ")
                self.close_field()
                ms = milestone(code, chapter, verse)
                self.para.add_run(ms)
                self.milestones.append((code, chapter, verse, ms))
                vr = self.para.add_run(str(verse))
                vr.font.superscript = True
                vr.bold = True
                self.para.add_run(" ")
                self.in_verse = True
                self.stats["verses"] += 1
                self.pending_space = False
                self.emit_inline(text, scripture=True)
                continue
            raise ValueError(f"{fname}: unhandled marker \\{mk} in line {line!r}")
        self.close_field()
        self.in_verse = False

    def build(self):
        cp = self.doc.core_properties
        cp.title = "Biblia Sacra Evangelica"
        cp.author = "Sebastian Schmidt; Conner Walts (ed.)"
        cp.subject = "Latin Bible translated by Sebastian Schmidt (Strasbourg, 1708), Oratio Press reader's edition"
        cp.language = "la"
        self.front_matter()
        files = sorted(glob.glob(os.path.join(USFM_DIR, "[0-9][0-9]-*.usfm")))
        files = [f for f in files if not os.path.basename(f).startswith("00-")]
        for f in files:
            self.book(f)
        attach_footnotes(self.doc, self.footnotes)
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        self.doc.save(OUT_PATH)
        return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--validate-only", action="store_true")
    args = ap.parse_args()
    if not args.validate_only:
        b = Builder()
        files = b.build()
        print(f"Wrote {OUT_PATH}")
        print(f"Books: {len(b.books)}  chapters: {b.stats['chapters']}  verses/milestones: {b.stats['verses']}  footnotes: {b.stats['footnotes']}")
        if b.unknown:
            print("UNKNOWN MARKERS:", dict(b.unknown))
            sys.exit(2)
    ok = validate(OUT_PATH)
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- validation
def docx_paragraphs(path):
    d = Document(path)
    return d, d.paragraphs


def validate(path):
    problems = []
    d = Document(path)
    paras = d.paragraphs
    texts = [p.text for p in paras]
    full = "\n".join(texts)
    h1 = [p.text for p in paras if p.style.name == "Heading 1"]
    h2 = [p.text for p in paras if p.style.name == "Heading 2"]
    ms = re.findall(r"\[\[@[^\]]+\]\]", full)
    # leftover USFM markers: backslash followed by a letter/digit
    leftovers = re.findall(r"\\[+]?[A-Za-z0-9]+", full)
    # footnotes text
    fn_texts = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "word/footnotes.xml" in names:
            fx = etree.fromstring(z.read("word/footnotes.xml"))
            W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            for fn in fx.findall(W + "footnote"):
                if fn.get(W + "type"):
                    continue
                fn_texts.append("".join(t.text or "" for t in fn.iter(W + "t")))
            rels = z.read("word/_rels/document.xml.rels").decode()
            if "relationships/footnotes" not in rels:
                problems.append("footnotes.xml not related")
            ct = z.read("[Content_Types].xml").decode()
            if "footnotes+xml" not in ct:
                problems.append("footnotes content type missing")
            docxml = z.read("word/document.xml").decode()
            refs = len(re.findall(r"<w:footnoteReference ", docxml))
        else:
            refs = 0
            problems.append("no footnotes.xml")
    for t in fn_texts:
        leftovers += re.findall(r"\\[+]?[A-Za-z0-9]+", t)
    # source counts
    src_verses = 0
    src_fn = 0
    src_books = 0
    for f in sorted(glob.glob(os.path.join(USFM_DIR, "*.usfm"))):
        s = open(f, encoding="utf-8").read()
        if os.path.basename(f).startswith("00-"):
            continue
        src_books += 1
        src_verses += len(re.findall(r"\\v \d+", s))
        src_fn += len(re.findall(r"\\f \+", s))
    book_h1 = [h for h in h1 if h not in ("Copyright", "Editor’s Note")]
    field_on = full.count(FIELD_ON)
    field_off = full.count(FIELD_OFF)
    dup = [k for k, v in Counter(ms).items() if v > 1]
    print("--- validation ---")
    print(f"file size: {os.path.getsize(path):,} bytes")
    print(f"Heading 1 (books): {len(book_h1)}  (source books: {src_books}); all Heading 1: {h1[:3]} ...")
    print(f"Heading 2: {len(h2)}")
    print(f"milestones: {len(ms)}  unique: {len(set(ms))}  (source verses: {src_verses})")
    print(f"field-on: {field_on}  field-off: {field_off}")
    print(f"footnotes: {len(fn_texts)} notes, {refs} references (source: {src_fn})")
    print(f"leftover USFM-like markers: {len(leftovers)} {leftovers[:10]}")
    special = [m for m in ms if "bible+" in m]
    print(f"datatype-specific milestones: {len(special)} {special}")
    lje = [m for m in ms if "Letter of Jeremiah" in m][:2]
    print(f"Letter of Jeremiah sample: {lje}")
    if len(book_h1) != 80 or src_books != 80:
        problems.append("book count != 80")
    if len(ms) != src_verses:
        problems.append("milestone count != source verse count")
    if dup:
        problems.append(f"duplicate milestones: {dup[:5]}")
    if field_on != field_off:
        problems.append("unbalanced bible fields")
    if leftovers:
        problems.append("leftover USFM markers")
    if len(fn_texts) != src_fn or refs != src_fn:
        problems.append("footnote count mismatch")
    # every milestone must be followed by a verse number and a bible field before next milestone
    bad_field = 0
    for p in paras:
        t = p.text
        parts = re.split(r"(\[\[@[^\]]+\]\])", t)
        for i in range(1, len(parts), 2):
            after = parts[i + 1]
            nxt = after.split("[[@")[0]
            if FIELD_ON not in nxt:
                bad_field += 1
    print(f"milestones not followed by a bible field in the same paragraph: {bad_field}")
    if bad_field:
        problems.append("milestone without bible field")
    print("PROBLEMS:" if problems else "OK: no problems found", problems if problems else "")
    return not problems


if __name__ == "__main__":
    main()
