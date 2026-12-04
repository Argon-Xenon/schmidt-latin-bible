import re, sys, json, pickle, pathlib, unicodedata
from latinlib import *
ROOT = pathlib.Path('/workspace/schmidt-latin-bible/ocr')
SECTIONS = ['front','OT','Apocrypha','NT']
PAGE_RE = re.compile(r'<!--\s*p\.\s*([^|]*?)\s*\|\s*phys\s*(\d+)')
BR_MARK = re.compile(r'\[[A-Za-z]{1,2}\]')
BRACE = re.compile(r'\{[^}]*\}')
VNUM = re.compile(r'^\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*[.)]\s+')

def book_label(path):
    stem = path.stem
    return re.sub(r'^\d+-', '', stem)

def tokens_in_text(text):
    """yield (surface, start, end) for each word-ish chunk, plus whether it ends line with hyphen"""
    for m in TOKEN_RE.finditer(text):
        yield m

tokens = []   # dict per token
verse_text = {}
stats = {'greek_hebrew_tokens':0, 'roman_numeral_tokens':0, 'files':0, 'lines':0}
for sec in SECTIONS:
    for f in sorted((ROOT/sec).glob('*.md')):
        if f.name.lower().startswith('readme'): continue
        stats['files'] += 1
        book = book_label(f); section = sec
        page = phys = None
        chap = 0; verse = 0
        pending = None   # (fragment dict) awaiting hyphen join
        lines = f.read_text(encoding='utf-8').splitlines()
        for ln in lines:
            ln = unicodedata.normalize('NFC', ln)
            m = PAGE_RE.search(ln)
            if m: page, phys = m.group(1), int(m.group(2)); continue
            if ln.startswith('<!--') or not ln.strip(): continue
            stats['lines'] += 1
            heading = False
            if ln.startswith('#'):
                heading = True
                hd = ln.lstrip('#').strip()
                if ln.startswith('##') and not ln.startswith('###'):
                    mm = re.search(r'\b([IVXLCDM]{1,7}|\d+)\b\.?', hd)
                    if mm:
                        tok = mm.group(1)
                        chap = int(tok) if tok.isdigit() else roman(tok)
                    else: chap += 1
                    verse = 0
                    # heading like "## CAPUT I." -> chapter marker only; don't tokenise numeral
                ln_text = hd
            else:
                mv = VNUM.match(ln)
                if mv:
                    verse = int(mv.group(1)); ln_text = ln[mv.end():]
                else:
                    ln_text = ln
                    if verse == 0: verse = 1
            if re.search(r'^\{summary omitted\}$', ln_text.strip()): continue
            ln_text = re.sub(r'(?<=[^\W\d_])-[ \t]+(?=[a-zæœ])', '\u2010', ln_text)
            ln_text = BRACE.sub(' ', ln_text); ln_text = BR_MARK.sub(' ', ln_text)
            ref = (book, chap, verse if not heading else 0)
            vk = (sec, book, chap, verse)
            if not heading: verse_text.setdefault(vk, []).append(ln_text.strip())
            ends_hyph = bool(re.search(LETTER + r'-\s*$', ln_text.strip()))
            ms = list(TOKEN_RE.finditer(ln_text))
            # trailing hyphen: TOKEN_RE won't include trailing '-', so the last token is the fragment
            for i, m in enumerate(ms):
                raw = m.group(0)
                nxt_pos = m.end()
                period = ln_text[nxt_pos:nxt_pos+1] == '.'
                last_on_line = (i == len(ms)-1)
                rec = dict(raw=raw, sec=sec, book=book, chap=chap, verse=ref[2], page=page, phys=phys,
                           period=period, heading=heading, parts=None, hyph_join=False)
                if pending is not None and i == 0:
                    fr = pending; pending = None
                    if raw[:1].islower() and not GREEK_HEB.search(raw):
                        fr['parts'] = [fr['raw'], raw]
                        fr['raw'] = fr['raw'] + raw
                        fr['hyph_join'] = True
                        fr['period'] = period
                        tokens.append(fr)
                        continue
                    else:
                        tokens.append(fr)   # fragment stands alone
                if last_on_line and ends_hyph and not heading:
                    pending = rec; continue
                if '\u2010' in raw:
                    parts = re.split(r"[-'’\u2010]", raw)
                    rec['parts'] = parts; rec['raw'] = ''.join(parts); rec['hyph_join'] = True
                elif '-' in raw or "'" in raw or '’' in raw:
                    parts = re.split(r"[-'’]", raw)
                    rec['parts'] = parts
                tokens.append(rec)
        if pending is not None: tokens.append(pending); pending=None
# post: classify skip classes
out = []
for t in tokens:
    raw = t['raw']
    if GREEK_HEB.search(raw) and not LATIN_LET.search(raw):
        stats['greek_hebrew_tokens'] += 1; continue
    if ROMAN_RE.fullmatch(raw) and len(raw) >= 1:
        stats['roman_numeral_tokens'] += 1; continue
    out.append(t)
verses = {k: ' '.join(v) for k, v in verse_text.items()}
pickle.dump({'tokens': out, 'verses': verses, 'stats': stats}, open('work/tokens.pkl', 'wb'))
print(stats, len(out))
