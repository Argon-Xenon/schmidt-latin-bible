"""Helpers for the visual review pass (v1.2): read the CURRENT built text, resolve a token occurrence to
(dir, book, ch, v, nth, phys, context), locate it on the scan with Tesseract TSV, make labelled crop montages."""
import re, json, sys, subprocess, os, glob
from pathlib import Path
BASE = Path("/workspace/schmidt-latin-bible")
sys.path.insert(0, str(BASE/"scripts")); sys.path.insert(0, str(BASE/"validation"))
import validation_patches as VP
from latinlib import fold
PHYS = re.compile(r'<!--\s*p\.\s*([^|]*?)\s*\|\s*phys\s*(\d+)')
TOK = re.compile(r"[^\W\d_]+(?:[-\u2010'’][^\W\d_]+)*")

def load_books():
    books = {}
    for d in ("front", "OT", "Apocrypha", "NT"):
        for f in sorted((BASE/"ocr"/d).glob("*.md")):
            txt = f.read_text().split("\n")
            lines = txt[2:]            # header comment + blank line
            if lines and lines[-1] == "": lines = lines[:-1]
            name = re.sub(r'^\d+-', '', f.stem)
            books[(d, name)] = lines
    return books

class Corpus:
    def __init__(self):
        self.books = load_books(); self.refs = {}; self.phys = {}
        for k, lines in self.books.items():
            self.refs[k] = VP.line_refs(lines)
            ph = []; cur = None; pg = ''
            for ln in lines:
                m = PHYS.match(ln) if ln.startswith('<!--') else None
                if m: pg, cur = m.group(1), int(m.group(2))
                ph.append((pg, cur))
            self.phys[k] = ph
    def occurrences(self, d, book, ch, v, token):
        """all occurrences of token in verse -> list of dict"""
        k = (d, book); lines = self.books[k]; out = []; n = 0
        for i, r in enumerate(self.refs[k]):
            if r != (ch, v): continue
            for m in VP._matches(lines[i], token):
                L = lines[i]; s, e = m.start(), m.end(); cb, ca = VP.context(L, s, e)
                out.append(dict(dir=d, book=book, ch=ch, v=v, before=token, nth=n, ctx_before=cb, ctx_after=ca, line=i, s=s, e=e,
                                page=self.phys[k][i][0], phys=self.phys[k][i][1], text=L))
                n += 1
        return out
    def neighbours(self, o, n=2):
        """n words before / after the occurrence (within its line; spill into neighbouring text lines)"""
        k = (o['dir'], o['book']); lines = self.books[k]
        L = o['text']; pre = TOK.findall(L[:o['s']]); post = TOK.findall(L[o['e']:])
        i = o['line']
        while len(pre) < n and i > 0:
            i -= 1
            if lines[i].startswith('<!--') or not lines[i].strip(): continue
            pre = TOK.findall(lines[i]) + pre
        i = o['line']
        while len(post) < n and i < len(lines)-1:
            i += 1
            if lines[i].startswith('<!--') or not lines[i].strip(): continue
            post = post + TOK.findall(re.sub(r'^\s*\d+[.)]\s+', '', lines[i]))
        return pre[-n:], post[:n]
