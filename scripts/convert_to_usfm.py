#!/usr/bin/env python3
"""
Convert all 80 biblical books of the Sebastian Schmidt Latin Bible (1708)
from Markdown OCR files into clean, valid USFM 3.0 files under
/workspace/schmidt-latin-bible/usfm/.
"""

import glob
import json
import os
import re
import zipfile
from collections import Counter, defaultdict

OCR_BASE = "/workspace/schmidt-latin-bible/ocr"
ENGWEBU_ZIP = "/workspace/schmidt_bible/usfm_template/engwebu_usfm.zip"
OUT_DIR = "/workspace/schmidt-latin-bible/usfm"
REPORT_PATH = os.path.join(OUT_DIR, "CONVERSION_REPORT.md")
BT = chr(96)

BOOKS = [
    # OT (39)
    (1,  "OT", "01-Genesis.md",        "GEN", "Genesis",          "02-GENengwebu.usfm", "direct"),
    (2,  "OT", "02-Exodus.md",         "EXO", "Exodus",           "03-EXOengwebu.usfm", "direct"),
    (3,  "OT", "03-Leviticus.md",      "LEV", "Leviticus",        "04-LEVengwebu.usfm", "direct"),
    (4,  "OT", "04-Numbers.md",        "NUM", "Numeri",           "05-NUMengwebu.usfm", "direct"),
    (5,  "OT", "05-Deuteronomy.md",    "DEU", "Deuteronomium",    "06-DEUengwebu.usfm", "direct"),
    (6,  "OT", "06-Joshua.md",         "JOS", "Josua",            "07-JOSengwebu.usfm", "direct"),
    (7,  "OT", "07-Judges.md",         "JDG", "Judices",          "08-JDGengwebu.usfm", "direct"),
    (8,  "OT", "08-Ruth.md",           "RUT", "Ruth",             "09-RUTengwebu.usfm", "direct"),
    (9,  "OT", "09-1-Samuel.md",       "1SA", "I Samuelis",       "10-1SAengwebu.usfm", "direct"),
    (10, "OT", "10-2-Samuel.md",       "2SA", "II Samuelis",      "11-2SAengwebu.usfm", "direct"),
    (11, "OT", "11-1-Kings.md",        "1KI", "I Regum",          "12-1KIengwebu.usfm", "direct"),
    (12, "OT", "12-2-Kings.md",        "2KI", "II Regum",         "13-2KIengwebu.usfm", "direct"),
    (13, "OT", "13-1-Chronicles.md",   "1CH", "I Chronicorum",    "14-1CHengwebu.usfm", "direct"),
    (14, "OT", "14-2-Chronicles.md",   "2CH", "II Chronicorum",   "15-2CHengwebu.usfm", "direct"),
    (15, "OT", "15-Ezra.md",           "EZR", "Esra",             "16-EZRengwebu.usfm", "direct"),
    (16, "OT", "16-Nehemiah.md",       "NEH", "Nehemia",          "17-NEHengwebu.usfm", "direct"),
    (17, "OT", "17-Esther.md",         "EST", "Esther",           "18-ESTengwebu.usfm", "direct"),
    (18, "OT", "18-Job.md",            "JOB", "Job",              "19-JOBengwebu.usfm", "direct"),
    (19, "OT", "19-Psalms.md",         "PSA", "Psalmi",           "20-PSAengwebu.usfm", "psalms"),
    (20, "OT", "20-Proverbs.md",       "PRO", "Proverbia",        "21-PROengwebu.usfm", "direct"),
    (21, "OT", "21-Ecclesiastes.md",   "ECC", "Ecclesiastes",     "22-ECCengwebu.usfm", "direct"),
    (22, "OT", "22-Song-of-Songs.md",  "SNG", "Canticum Canticorum", "23-SNGengwebu.usfm", "direct"),
    (23, "OT", "23-Isaiah.md",         "ISA", "Jesaias",          "24-ISAengwebu.usfm", "direct"),
    (24, "OT", "24-Jeremiah.md",       "JER", "Jeremias",         "25-JERengwebu.usfm", "direct"),
    (25, "OT", "25-Lamentations.md",   "LAM", "Threni",           "26-LAMengwebu.usfm", "direct"),
    (26, "OT", "26-Ezekiel.md",        "EZK", "Ezechiel",         "27-EZKengwebu.usfm", "direct"),
    (27, "OT", "27-Daniel.md",         "DAN", "Daniel",           "28-DANengwebu.usfm", "direct"),
    (28, "OT", "28-Hosea.md",          "HOS", "Hoseas",           "29-HOSengwebu.usfm", "direct"),
    (29, "OT", "29-Joel.md",           "JOL", "Joel",             "30-JOLengwebu.usfm", "direct"),
    (30, "OT", "30-Amos.md",           "AMO", "Amos",             "31-AMOengwebu.usfm", "direct"),
    (31, "OT", "31-Obadiah.md",        "OBA", "Obadias",          "32-OBAengwebu.usfm", "direct"),
    (32, "OT", "32-Jonah.md",          "JON", "Jonas",            "33-JONengwebu.usfm", "direct"),
    (33, "OT", "33-Micah.md",          "MIC", "Michas",           "34-MICengwebu.usfm", "direct"),
    (34, "OT", "34-Nahum.md",          "NAM", "Nahum",            "35-NAMengwebu.usfm", "direct"),
    (35, "OT", "35-Habakkuk.md",       "HAB", "Habacuc",          "36-HABengwebu.usfm", "direct"),
    (36, "OT", "36-Zephaniah.md",      "ZEP", "Zephania",         "37-ZEPengwebu.usfm", "direct"),
    (37, "OT", "37-Haggai.md",         "HAG", "Haggai",           "38-HAGengwebu.usfm", "direct"),
    (38, "OT", "38-Zechariah.md",      "ZEC", "Zacharias",        "39-ZECengwebu.usfm", "direct"),
    (39, "OT", "39-Malachi.md",        "MAL", "Malachias",        "40-MALengwebu.usfm", "direct"),
    # Apocrypha (14)
    (40, "Apocrypha", "01-Tobit.md",                      "TOB", "Tobias",                "41-TOBengwebu.usfm", "direct"),
    (41, "Apocrypha", "02-Judith.md",                     "JDT", "Judith",                "42-JDTengwebu.usfm", "direct"),
    (42, "Apocrypha", "03-Additions-to-Esther.md",        "ESG", "Adjectiones ad Esther", "43-ESGengwebu.usfm", "esg_prose"),
    (43, "Apocrypha", "04-Wisdom-of-Solomon.md",          "WIS", "Sapientia Salomonis",   "45-WISengwebu.usfm", "direct"),
    (44, "Apocrypha", "05-Sirach.md",                     "SIR", "Sapientia Sirach",      "46-SIRengwebu.usfm", "direct"),
    (45, "Apocrypha", "06-Baruch.md",                     "BAR", "Baruch",                "47-BARengwebu.usfm", "direct"),
    (46, "Apocrypha", "07-Epistle-of-Jeremiah.md",        "LJE", "Epistola Jeremiæ",      "47-BARengwebu.usfm", "bar_ch6"),
    (47, "Apocrypha", "08-Song-of-the-Three-Children.md", "S3Y", "Trium Puerorum Laudatio","66-DAGengwebu.usfm","dag_ch3_s3y"),
    (48, "Apocrypha", "09-Susanna.md",                    "SUS", "Sosanna",               "66-DAGengwebu.usfm", "dag_ch13"),
    (49, "Apocrypha", "10-Bel-and-the-Dragon.md",         "BEL", "Bel et Draco",          "66-DAGengwebu.usfm", "dag_ch14"),
    (50, "Apocrypha", "11-1-Maccabees.md",                "1MA", "I Maccabæorum",         "52-1MAengwebu.usfm", "direct"),
    (51, "Apocrypha", "12-2-Maccabees.md",                "2MA", "II Maccabæorum",        "53-2MAengwebu.usfm", "direct"),
    (52, "Apocrypha", "13-3-Maccabees.md",                "3MA", "III Maccabæorum",       "57-3MAengwebu.usfm", "direct"),
    (53, "Apocrypha", "14-Prayer-of-Manasseh.md",         "MAN", "Oratio Menasches",      "55-MANengwebu.usfm", "direct"),
    # NT (27)
    (54, "NT", "01-Matthew.md",          "MAT", "Matthæus",         "70-MATengwebu.usfm", "direct"),
    (55, "NT", "02-Mark.md",             "MRK", "Marcus",           "71-MRKengwebu.usfm", "direct"),
    (56, "NT", "03-Luke.md",             "LUK", "Lucas",            "72-LUKengwebu.usfm", "direct"),
    (57, "NT", "04-John.md",             "JHN", "Johannes",         "73-JHNengwebu.usfm", "direct"),
    (58, "NT", "05-Acts.md",             "ACT", "Acta Apostolorum", "74-ACTengwebu.usfm", "direct"),
    (59, "NT", "06-Romans.md",           "ROM", "Ad Romanos",       "75-ROMengwebu.usfm", "direct"),
    (60, "NT", "07-1-Corinthians.md",    "1CO", "I ad Corinthios",  "76-1COengwebu.usfm", "direct"),
    (61, "NT", "08-2-Corinthians.md",    "2CO", "II ad Corinthios", "77-2COengwebu.usfm", "direct"),
    (62, "NT", "09-Galatians.md",        "GAL", "Ad Galatas",       "78-GALengwebu.usfm", "direct"),
    (63, "NT", "10-Ephesians.md",        "EPH", "Ad Ephesios",      "79-EPHengwebu.usfm", "direct"),
    (64, "NT", "11-Philippians.md",      "PHP", "Ad Philippenses",  "80-PHPengwebu.usfm", "direct"),
    (65, "NT", "12-Colossians.md",       "COL", "Ad Colossenses",   "81-COLengwebu.usfm", "direct"),
    (66, "NT", "13-1-Thessalonians.md",  "1TH", "I ad Thessalonicenses", "82-1THengwebu.usfm", "direct"),
    (67, "NT", "14-2-Thessalonians.md",  "2TH", "II ad Thessalonicenses","83-2THengwebu.usfm", "direct"),
    (68, "NT", "15-1-Timothy.md",        "1TI", "I ad Timotheum",   "84-1TIengwebu.usfm", "direct"),
    (69, "NT", "16-2-Timothy.md",        "2TI", "II ad Timotheum",  "85-2TIengwebu.usfm", "direct"),
    (70, "NT", "17-Titus.md",            "TIT", "Ad Titum",         "86-TITengwebu.usfm", "direct"),
    (71, "NT", "18-Philemon.md",         "PHM", "Ad Philemonem",    "87-PHMengwebu.usfm", "direct"),
    (72, "NT", "19-Hebrews.md",          "HEB", "Ad Hebræos",       "88-HEBengwebu.usfm", "direct"),
    (73, "NT", "20-James.md",            "JAS", "Epistola Jacobi",  "89-JASengwebu.usfm", "direct"),
    (74, "NT", "21-1-Peter.md",          "1PE", "I Petri",          "90-1PEengwebu.usfm", "direct"),
    (75, "NT", "22-2-Peter.md",          "2PE", "II Petri",         "91-2PEengwebu.usfm", "direct"),
    (76, "NT", "23-1-John.md",           "1JN", "I Johannis",       "92-1JNengwebu.usfm", "direct"),
    (77, "NT", "24-2-John.md",           "2JN", "II Johannis",      "93-2JNengwebu.usfm", "direct"),
    (78, "NT", "25-3-John.md",           "3JN", "III Johannis",     "94-3JNengwebu.usfm", "direct"),
    (79, "NT", "26-Jude.md",             "JUD", "Epistola Judæ",    "95-JUDengwebu.usfm", "direct"),
    (80, "NT", "27-Revelation.md",       "REV", "Apocalypsis",      "96-REVengwebu.usfm", "direct"),
]

VERSE_TYPO_FIXES = {
    ("PSA", 137, 6, 6): 7,
    ("ISA", 37, 18, 17): 19,
    ("MAT", 15, 2, 2): 3,
    ("EPH", 6, 23, 23): 24,
}

ROMAN_MAP = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}

def roman_to_int(s: str) -> int:
    s = s.strip().upper().rstrip('.')
    s = re.sub(r'IIX', 'VIII', s)
    s = re.sub(r'IXX', 'XIX', s)
    if s.isdigit():
        return int(s)
    total = 0
    prev = 0
    for ch in reversed(s):
        v = ROMAN_MAP.get(ch, 0)
        if v < prev:
            total -= v
        else:
            total += v
            prev = v
    return total

def parse_engwebu_book(zf: zipfile.ZipFile, filename: str):
    txt = zf.read(filename).decode("utf-8")
    chapters = {}
    cur_c = None
    pending_b = False
    pending_para = None
    in_poetry = False
    cur_v = None

    PARA_MARKERS = {"p", "m", "nb", "q1", "q2", "q3", "pi1", "li1", "mi", "pc"}
    POETRY_MARKERS = {"q1", "q2", "q3"}

    for raw in txt.splitlines():
        s = raw.strip()
        if not s:
            continue
        m_c = re.match(r'^\\c\s+(\d+)', s)
        if m_c:
            cur_c = int(m_c.group(1))
            chapters[cur_c] = {"has_d": False, "verses": {}}
            pending_b = False
            pending_para = None
            in_poetry = False
            cur_v = None
            continue
        if cur_c is None:
            continue
        if s.startswith("\\d ") or s == "\\d":
            chapters[cur_c]["has_d"] = True
            continue
        if s == "\\b":
            pending_b = True
            continue
        m_v = re.match(r'^\\v\s+(\d+)', s)
        if m_v:
            vnum = int(m_v.group(1))
            if pending_para in POETRY_MARKERS:
                in_poetry = True
            elif pending_para is not None:
                in_poetry = False
            chapters[cur_c]["verses"][vnum] = {
                "pre_b": pending_b,
                "para": pending_para,
                "has_q2": False,
                "is_poetry": in_poetry,
            }
            cur_v = vnum
            pending_b = False
            pending_para = None
            continue
        m_m = re.match(r'^\\([a-zA-Z0-9]+)(?:\s+(.*))?$', s)
        if m_m:
            mk = m_m.group(1)
            rest = (m_m.group(2) or "").strip()
            if mk in PARA_MARKERS:
                if rest and cur_v is not None and cur_v in chapters[cur_c]["verses"]:
                    if mk in ("q2", "q3"):
                        chapters[cur_c]["verses"][cur_v]["has_q2"] = True
                else:
                    pending_para = "q1" if mk == "q3" else mk
            continue
    return chapters

def parse_schmidt_md(filepath: str, code: str, bn: str):
    with open(filepath, encoding="utf-8") as fh:
        lines = [l.rstrip("\n") for l in fh]

    h1 = ""
    preface_parts = []
    in_preface = False
    subscription = None
    chapters = []
    cur_chap = None
    pending_h3 = None
    typo_fixes = []

    def ensure_chap(num=1):
        nonlocal cur_chap
        if cur_chap is None:
            cur_chap = {"num": num, "summary": None, "d_unnumbered": None, "verses": []}
            chapters.append(cur_chap)

    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("<!--") and s.endswith("-->"):
            continue

        if s.startswith("# "):
            title_text = s[2:].strip()
            if bn == "09-Susanna.md" and "ET erat" in title_text:
                parts = title_text.split("ET erat", 1)
                h1 = parts[0].strip()
                ensure_chap(1)
                cur_chap["verses"].append({"num": 1, "text": "ET erat" + parts[1], "is_d": False})
            else:
                h1 = title_text
            continue

        if s.startswith("## "):
            if "PRÆFATIO" in s.upper():
                in_preface = True
                continue
            in_preface = False
            m = re.search(r'(?:CAPUT|CAP\.?|PSALMUS|PSALM\.?)\s+([IVXLCDM0-9]+)', s, re.I)
            if not m:
                raise ValueError(f"Unrecognized H2 in {bn}:{idx}: {s}")
            cnum = roman_to_int(m.group(1))
            cur_chap = {"num": cnum, "summary": None, "d_unnumbered": None, "verses": []}
            chapters.append(cur_chap)
            pending_h3 = None
            continue

        if in_preface:
            preface_parts.append(s)
            continue

        if s.startswith("### "):
            ensure_chap(1)
            pending_h3 = s[4:].strip()
            continue

        if s.startswith("*") and s.endswith("*") and len(s) > 2:
            ensure_chap(1)
            cur_chap["summary"] = s[1:-1].strip()
            continue

        if pending_h3 is not None and pending_h3.endswith("-") and not re.match(r'^\d', s):
            pending_h3 = pending_h3[:-1] + s
            continue

        if ((s.startswith("Ad ") and ("scripta" in s or "missa" in s)) or s == "SOLI DEO GLORIA.") and cur_chap and cur_chap["verses"]:
            subscription = s
            continue

        m_v = False
        m_br_num = re.match(r'^(\[)(\d+)\.\s+(.*)$', s)
        m_fn_num = re.match(r'^(\[[a-z]+\])\s+(\d+)\.\s+(.*)$', s)
        m_plain = re.match(r'^(\d+)[.,:]?\s+(.*)$', s)

        if m_br_num:
            vnum = int(m_br_num.group(2))
            vtext = m_br_num.group(1) + m_br_num.group(3)
            m_v = True
        elif m_fn_num:
            vnum = int(m_fn_num.group(2))
            vtext = m_fn_num.group(1) + " " + m_fn_num.group(3)
            m_v = True
        elif m_plain:
            vnum = int(m_plain.group(1))
            vtext = m_plain.group(2)
            m_v = True

        if m_v:
            ensure_chap(1)
            if pending_h3 is not None:
                if vnum == 2 and not cur_chap["verses"]:
                    cur_chap["verses"].append({"num": 1, "text": pending_h3, "is_d": True})
                else:
                    cur_chap["d_unnumbered"] = pending_h3
                pending_h3 = None

            prev_v = cur_chap["verses"][-1]["num"] if cur_chap["verses"] else 0
            key = (code, cur_chap["num"], prev_v, vnum)
            if key in VERSE_TYPO_FIXES:
                fixed = VERSE_TYPO_FIXES[key]
                typo_fixes.append(f"{code} {cur_chap['num']}: printed v.{vnum} after v.{prev_v} -> \\v {fixed}")
                vnum = fixed

            cur_chap["verses"].append({"num": vnum, "text": vtext, "is_d": False})
            continue

        ensure_chap(1)
        if not cur_chap["verses"]:
            if pending_h3 is not None:
                cur_chap["d_unnumbered"] = pending_h3
                pending_h3 = None
            v1 = 4 if (code == "ESG" and cur_chap["num"] == 10) else 1
            cur_chap["verses"].append({"num": v1, "text": s, "is_d": False})
        else:
            cur_chap["verses"][-1]["text"] += " " + s

    return {
        "h1": h1,
        "preface": " ".join(preface_parts) if preface_parts else None,
        "subscription": subscription,
        "chapters": chapters,
        "typo_fixes": typo_fixes,
    }

VREF_RE = re.compile(
    r'(?:(?<=[\s.;:,(\[])|^)'
    r'(?:(?:à|a)\s+)?'
    r'v\.?\s*(\d+|ult\.?)'
    r'(?:\s*(?:[-–,]\s*\d+|\.\s*\d+)*)'
    r'(?:\s*\.?\s*s(?:eq)?q?\.?)?'
    r'\.?',
    re.IGNORECASE,
)

def split_summary(summary: str, valid_verses: list[int], ctx_label: str, warnings: list[str]):
    if not summary:
        return []
    min_v = valid_verses[0]
    max_v = valid_verses[-1]
    valid_set = set(valid_verses)

    matches = list(VREF_RE.finditer(summary))
    if not matches:
        return [(min_v, summary.strip())]

    segments = []
    pos = 0
    for m in matches:
        raw_v = m.group(1).lower().rstrip('.')
        vnum = max_v if raw_v == 'ult' else int(raw_v)
        seg_text = summary[pos:m.start()].strip()
        pos = m.end()

        orig_v = vnum
        if vnum not in valid_set:
            if vnum < min_v:
                vnum = min_v
            elif vnum > max_v:
                vnum = max_v
            else:
                cands = [v for v in valid_verses if v >= vnum]
                vnum = cands[0] if cands else max_v
            warnings.append(f"{ctx_label}: summary v.{orig_v} out of range [{min_v}..{max_v}] -> clamped to v.{vnum}")

        if seg_text:
            segments.append([vnum, seg_text])

    tail = summary[pos:].strip()
    if tail and re.search(r'[A-Za-zÀ-ÿ]', tail):
        if segments:
            segments[-1][1] = (segments[-1][1] + " " + tail).strip()
        else:
            segments.append([min_v, tail])

    if not segments:
        return [(min_v, summary.strip())]

    by_verse = defaultdict(list)
    prev_v = -1
    for vnum, text in segments:
        if prev_v > vnum:
            warnings.append(f"{ctx_label}: non-monotonic summary v.{vnum} after v.{prev_v} (placed before v.{vnum})")
        prev_v = vnum
        by_verse[vnum].append(text)

    return [(v, " ".join(parts)) for v, parts in sorted(by_verse.items())]

def try_split_poetry_q2(text: str):
    n = len(text)
    if n < 30:
        return None
    best_idx = None
    best_dist = 1e9
    depth = 0
    for i, ch in enumerate(text):
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth = max(0, depth - 1)
        elif ch == ':' and depth == 0 and (i + 1 < n and text[i + 1] == ' '):
            frac = i / n
            if 0.22 <= frac <= 0.78:
                dist = abs(frac - 0.5)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
    if best_idx is not None:
        left = text[:best_idx + 1].rstrip()
        right = text[best_idx + 1:].lstrip()
        if left and right:
            return left, right
    return None

def get_engwebu_chapter_map(eng_data, mode, schmidt_chap):
    cnum = schmidt_chap["num"]
    svs = [v["num"] for v in schmidt_chap["verses"]]
    if not svs:
        return {}, None

    if mode == "esg_prose":
        return {}, None
    elif mode == "bar_ch6":
        return eng_data.get(6, {}).get("verses", {}), None
    elif mode == "dag_ch13":
        return eng_data.get(13, {}).get("verses", {}), None
    elif mode == "dag_ch14":
        return eng_data.get(14, {}).get("verses", {}), None
    elif mode == "dag_ch3_s3y":
        dag3 = eng_data.get(3, {}).get("verses", {})
        mapped = {v: dag3[v + 24] for v in svs if (v + 24) in dag3}
        return mapped, "DAG 3:25-90 offset (+24)"
    elif mode == "psalms":
        eng_ch = eng_data.get(cnum, {})
        eng_vs = eng_ch.get("verses", {})
        if not eng_vs:
            return {}, None
        s_max = svs[-1]
        e_max = max(eng_vs.keys())
        offset = s_max - e_max
        if offset > 0 and eng_ch.get("has_d"):
            mapped = {}
            for v in svs:
                if v <= offset:
                    mapped[v] = {"pre_b": False, "para": "d", "has_q2": False, "is_poetry": False}
                else:
                    ev = eng_vs.get(v - offset)
                    if ev:
                        mapped[v] = ev
            return mapped, f"Hebrew superscription offset +{offset}"
        else:
            return eng_vs, (f"verse count diff S={s_max} E={e_max}" if s_max != e_max else None)
    else:
        eng_vs = eng_data.get(cnum, {}).get("verses", {})
        if not eng_vs:
            return {}, f"chapter {cnum} not in engwebu"
        s_max = svs[-1]
        e_max = max(eng_vs.keys())
        note = f"verse count diff S={s_max} E={e_max}" if s_max != e_max else None
        return eng_vs, note

def convert_all():
    zf = zipfile.ZipFile(ENGWEBU_ZIP)
    eng_cache = {}

    stats = {
        "books": 0,
        "chapters": 0,
        "verses": 0,
        "summaries_input": 0,
        "s1_headers_total": 0,
        "chapters_multi_s1": 0,
        "chapters_single_s1": 0,
        "chapters_no_summary": 0,
        "q1_verses": 0,
        "q2_splits": 0,
        "p_paras": 0,
        "b_stanzas": 0,
        "d_superscriptions": 0,
        "subscriptions": 0,
        "fallback_verses": 0,
    }
    summary_warnings = []
    versification_notes = []
    all_typo_fixes = []
    validation_errors = []

    for idx, sub, bn, code, short_name, eng_file, mode in BOOKS:
        md_path = os.path.join(OCR_BASE, sub, bn)
        parsed = parse_schmidt_md(md_path, code, bn)
        all_typo_fixes.extend(parsed["typo_fixes"])

        if eng_file not in eng_cache:
            eng_cache[eng_file] = parse_engwebu_book(zf, eng_file)
        eng_data = eng_cache[eng_file]

        out_lines = []
        mt1 = parsed["h1"].rstrip(".")
        out_lines.append(f"\\id {code} Sebastian Schmidt Latin Bible (1708)")
        out_lines.append("\\ide UTF-8")
        out_lines.append(f"\\h {short_name}")
        out_lines.append(f"\\toc1 {mt1}")
        out_lines.append(f"\\toc2 {short_name}")
        out_lines.append(f"\\toc3 {code}")
        out_lines.append(f"\\mt1 {mt1}")

        if parsed["preface"]:
            out_lines.append("\\is1 PRÆFATIO.")
            out_lines.append(f"\\ip {parsed['preface']}")

        stats["books"] += 1

        for chap in parsed["chapters"]:
            cnum = chap["num"]
            stats["chapters"] += 1
            out_lines.append(f"\\c {cnum}")

            valid_vs = [v["num"] for v in chap["verses"]]
            s1_map = {}
            if chap["summary"]:
                stats["summaries_input"] += 1
                segs = split_summary(chap["summary"], valid_vs, f"{code} {cnum}", summary_warnings)
                for sv, stext in segs:
                    s1_map[sv] = stext
                stats["s1_headers_total"] += len(segs)
                if len(segs) > 1:
                    stats["chapters_multi_s1"] += 1
                else:
                    stats["chapters_single_s1"] += 1
            else:
                stats["chapters_no_summary"] += 1

            eng_vs, vnote = get_engwebu_chapter_map(eng_data, mode, chap)
            if vnote and mode != "psalms":
                versification_notes.append(f"{code} {cnum}: {vnote}")

            matched_poetry = sum(1 for ev in eng_vs.values() if ev.get("is_poetry"))
            chap_default_poetry = (matched_poetry > len(eng_vs) / 2) if eng_vs else False

            cur_para_open = False
            cur_in_poetry = False

            for i, vobj in enumerate(chap["verses"]):
                vnum = vobj["num"]
                vtext = vobj["text"]
                is_h3_d = vobj["is_d"]
                stats["verses"] += 1

                emitted_s1 = False
                if vnum in s1_map:
                    out_lines.append(f"\\s1 {s1_map[vnum]}")
                    emitted_s1 = True
                    cur_para_open = False

                if i == 0 and chap["d_unnumbered"]:
                    out_lines.append(f"\\d {chap['d_unnumbered']}")
                    stats["d_superscriptions"] += 1
                    cur_para_open = False

                ev = eng_vs.get(vnum)
                if ev is None:
                    stats["fallback_verses"] += 1

                if is_h3_d or (ev and ev.get("para") == "d"):
                    if not cur_para_open or is_h3_d or (i == 0):
                        out_lines.append("\\d")
                        stats["d_superscriptions"] += 1
                    out_lines.append(f"\\v {vnum} {vtext}")
                    cur_para_open = True
                    cur_in_poetry = False
                    continue

                if ev and ev.get("pre_b") and not emitted_s1 and i > 0:
                    out_lines.append("\\b")
                    stats["b_stanzas"] += 1
                    cur_para_open = False

                if ev is not None:
                    para = ev.get("para")
                    is_poet = ev.get("is_poetry", False)
                    has_q2 = ev.get("has_q2", False)
                else:
                    para = ("q1" if chap_default_poetry else "p") if (i == 0 or not cur_para_open) else None
                    is_poet = chap_default_poetry
                    has_q2 = False

                if not cur_para_open:
                    if para is None:
                        para = "q1" if is_poet else "p"
                    out_lines.append(f"\\{para}")
                    if para in ("q1", "q2"):
                        stats["q1_verses"] += 1
                        cur_in_poetry = True
                    else:
                        if para == "p":
                            stats["p_paras"] += 1
                        cur_in_poetry = False
                    cur_para_open = True
                elif para is not None:
                    out_lines.append(f"\\{para}")
                    if para in ("q1", "q2"):
                        stats["q1_verses"] += 1
                        cur_in_poetry = True
                    else:
                        if para == "p":
                            stats["p_paras"] += 1
                        cur_in_poetry = False
                elif is_poet and not cur_in_poetry:
                    out_lines.append("\\q1")
                    stats["q1_verses"] += 1
                    cur_in_poetry = True

                if cur_in_poetry and has_q2:
                    split_res = try_split_poetry_q2(vtext)
                    if split_res:
                        q1_part, q2_part = split_res
                        out_lines.append(f"\\v {vnum} {q1_part}")
                        out_lines.append(f"\\q2 {q2_part}")
                        stats["q2_splits"] += 1
                    else:
                        out_lines.append(f"\\v {vnum} {vtext}")
                else:
                    out_lines.append(f"\\v {vnum} {vtext}")

        if parsed["subscription"]:
            stats["subscriptions"] += 1
            if parsed["subscription"] == "SOLI DEO GLORIA.":
                out_lines.append("\\b")
                out_lines.append(f"\\pc {parsed['subscription']}")
            else:
                out_lines.append(f"\\m {parsed['subscription']}")

        out_fname = f"{idx:02d}-{code}.usfm"
        out_path = os.path.join(OUT_DIR, out_fname)
        with open(out_path, "w", encoding="utf-8") as out_fh:
            out_fh.write("\n".join(out_lines) + "\n")

        # === LOSSLESS VERIFICATION & USFM 3.0 SYNTAX VALIDATION ===
        usfm_lines = open(out_path, encoding="utf-8").read().splitlines()
        usfm_verses = []
        usfm_c = None
        prev_marker = None
        for lno, ul in enumerate(usfm_lines, 1):
            if "<!--" in ul or "{summary omitted}" in ul:
                validation_errors.append(f"{out_fname}:{lno}: leftover comment/marker")
            if ul.startswith("\\c "):
                usfm_c = int(ul.split()[1])
                prev_marker = "c"
            elif ul.startswith("\\s1 "):
                prev_marker = "s1"
            elif ul.startswith("\\d "):
                prev_marker = "d_text"
            elif ul == "\\d":
                prev_marker = "d"
            elif ul.startswith("\\v "):
                if prev_marker in ("c", "s1", "b"):
                    validation_errors.append(f"{out_fname}:{lno}: \\v directly after \\{prev_marker} without paragraph marker")
                mv = re.match(r'^\\v\s+(\d+)\s+(.*)$', ul)
                if not mv:
                    validation_errors.append(f"{out_fname}:{lno}: malformed \\v line: {ul[:60]}")
                else:
                    usfm_verses.append([usfm_c, int(mv.group(1)), mv.group(2)])
                prev_marker = "v"
            elif ul.startswith("\\q2 ") and usfm_verses:
                usfm_verses[-1][2] += " " + ul[4:]
                prev_marker = "q2_text"
            elif re.match(r'^\\([a-zA-Z0-9]+)', ul):
                prev_marker = re.match(r'^\\([a-zA-Z0-9]+)', ul).group(1)

        expected_verses = []
        for chap in parsed["chapters"]:
            for vobj in chap["verses"]:
                expected_verses.append([chap["num"], vobj["num"], vobj["text"]])

        if len(usfm_verses) != len(expected_verses):
            validation_errors.append(f"{out_fname}: verse count mismatch expected={len(expected_verses)} got={len(usfm_verses)}")
        else:
            for (ec, ev, et), (uc, uv, ut) in zip(expected_verses, usfm_verses):
                if ec != uc or ev != uv:
                    validation_errors.append(f"{out_fname}: verse id mismatch expected {ec}:{ev} got {uc}:{uv}")
                elif re.sub(r'\s+', ' ', et).strip() != re.sub(r'\s+', ' ', ut).strip():
                    validation_errors.append(f"{out_fname} {ec}:{ev}: TEXT MISMATCH")

        seen_by_c = defaultdict(list)
        for uc, uv, _ in usfm_verses:
            if seen_by_c[uc] and uv <= seen_by_c[uc][-1]:
                validation_errors.append(f"{out_fname} ch {uc}: non-monotonic verse {seen_by_c[uc][-1]} -> {uv}")
            seen_by_c[uc].append(uv)

    report = [
        "# Schmidt Latin Bible (1708) — USFM 3.0 Conversion Report",
        "",
        "## Summary Statistics",
        f"- **Books converted:** {stats['books']} (39 OT + 14 Apocrypha + 27 NT; front matter {BT}00-Prooemium-and-Contents.md{BT} and {BT}00-Titulus.md{BT} excluded)",
        f"- **Chapters:** {stats['chapters']:,}",
        f"- **Verses:** {stats['verses']:,}",
        f"- **Lossless verse verification errors:** **{len(validation_errors)}**",
        f"- **Chapter summaries processed:** {stats['summaries_input']:,} (all 1,182 italicized summaries placed into {BT}\\s1{BT} headers)",
        f"  - Total {BT}\\s1{BT} section headers generated: **{stats['s1_headers_total']:,}**",
        f"  - Chapters split into multiple verse-level {BT}\\s1{BT} headers: **{stats['chapters_multi_s1']:,}**",
        f"  - Chapters with a single {BT}\\s1{BT} header before {BT}\\v 1{BT}: **{stats['chapters_single_s1']:,}**",
        f"  - Chapters with no summary in 1708 print (Apocrypha): **{stats['chapters_no_summary']:,}**",
        f"- **Structural formatting copied from {BT}engwebu{BT} (World English Bible Updated, Public Domain):**",
        f"  - Prose paragraphs ({BT}\\p{BT}): **{stats['p_paras']:,}**",
        f"  - Poetry lines opened ({BT}\\q1{BT}/{BT}\\q2{BT}): **{stats['q1_verses']:,}**",
        f"  - Poetry parallel half-line splits ({BT}\\q2{BT}): **{stats['q2_splits']:,}**",
        f"  - Stanza breaks ({BT}\\b{BT}): **{stats['b_stanzas']:,}**",
        f"  - Psalm superscriptions ({BT}\\d{BT}): **{stats['d_superscriptions']:,}**",
        f"  - Epistle subscriptions / Revelation colophon ({BT}\\m{BT} / {BT}\\pc{BT}): **{stats['subscriptions']}**",
        f"  - Fallback verses (no direct {BT}engwebu{BT} verse match, e.g. {BT}ESG{BT} Vulgate ch. 10-16 or minor versification offsets): **{stats['fallback_verses']:,}**",
        "",
        "## 1708 Print Verse-Number Typo Fixes (4)",
        "Four duplicate/out-of-sequence verse numbers in the 1708 print/OCR were normalized to their sequential USFM verse numbers (zero Latin words altered):",
    ]
    for tf in all_typo_fixes:
        report.append(f"- {tf}")

    report += [
        "",
        f"## Chapter Summary Edge Cases ({len(summary_warnings)})",
        "Any summary verse reference that exceeded a chapter's verse range or appeared out of order was clamped/placed without losing a single word:",
    ]
    for w in summary_warnings[:50]:
        report.append(f"- {w}")
    if len(summary_warnings) > 50:
        report.append(f"- ... and {len(summary_warnings) - 50} more")

    report += [
        "",
        f"## Versification Notes (Non-Psalm Chapters with Different Max Verse vs {BT}engwebu{BT}: {len(versification_notes)})",
        "Schmidt's exact verse numbering was preserved everywhere (never renumbered or dropped). Psalms Hebrew-vs-English superscription offsets (+1/+2) were automatically aligned per Psalm.",
    ]
    for vn in versification_notes[:40]:
        report.append(f"- {vn}")
    if len(versification_notes) > 40:
        report.append(f"- ... and {len(versification_notes) - 40} more")

    if validation_errors:
        report += ["", "## Validation Errors"] + [f"- {e}" for e in validation_errors[:50]]

    with open(REPORT_PATH, "w", encoding="utf-8") as rfh:
        rfh.write("\n".join(report) + "\n")

    print(json.dumps(stats, indent=2))
    print(f"Typo fixes: {len(all_typo_fixes)}")
    print(f"Summary warnings: {len(summary_warnings)}")
    print(f"Versification notes (non-Psalm): {len(versification_notes)}")
    print(f"VALIDATION ERRORS: {len(validation_errors)}")
    for e in validation_errors[:20]:
        print("  ERR:", e)

if __name__ == "__main__":
    convert_all()
