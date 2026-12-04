#!/usr/bin/env python3
"""Validation patch step (dictionary check -> targeted Gemini page check), applied inside build_all.py after the Corrigenda,
so a rebuild re-applies every change.  Patch list: notes/validation_patches.json (written by scripts/make_validation_patches.py from
ocr/work/validation_gemini/p*.json plus the Tesseract-agreement fixes).  Each patch addresses ONE token occurrence:
   dir, book, ch, v (verse; 0 = heading line), before (token exactly as in the build), nth (0-based occurrence of that token in the verse),
   ctx_before/ctx_after (12 chars around it, checked before applying), after (replacement; '' = delete a repeated line-end fragment).
Only patches with action == 'apply' change text; 'confirm' (printed form really is odd = Schmidt's own spelling) and 'uncertain' are logged only.
Disable with APPLY_VALIDATION_PATCHES=0."""
import re, json, sys, collections
from pathlib import Path
BASE = Path("/workspace/schmidt-latin-bible")
sys.path.insert(0, str(BASE/"validation"))
from latinlib import roman
PATCH_JSON = BASE/"notes/validation_patches.json"
LET = r"[^\W\d_]"
VNUM = re.compile(r'^\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*[.)]\s+')
PAGE = re.compile(r'<!--\s*p\.')

def line_refs(lines):
    """same chapter/verse bookkeeping as validation/tokenize_corpus.py -> list of (chap, verse) or None per line"""
    chap = 0; verse = 0; out = []
    for ln in lines:
        if ln is None or ln.startswith('<!--') or not ln.strip(): out.append(None); continue
        if ln.startswith('#'):
            hd = ln.lstrip('#').strip()
            if ln.startswith('##') and not ln.startswith('###'):
                mm = re.search(r'\b([IVXLCDM]{1,7}|\d+)\b\.?', hd)
                if mm:
                    tok = mm.group(1); chap = int(tok) if tok.isdigit() else roman(tok)
                else: chap += 1
                verse = 0
            out.append((chap, 0)); continue
        if re.search(r'^\{summary omitted\}$', ln.strip()): out.append(None); continue
        mv = VNUM.match(ln)
        if mv: verse = int(mv.group(1))
        elif verse == 0: verse = 1
        out.append((chap, verse))
    return out

def _matches(line, token):
    # skip the leading verse number, bracket markers and {..}
    start = 0
    mv = VNUM.match(line)
    if mv: start = mv.end()
    pat = re.compile(r'(?<!' + LET + r')' + re.escape(token) + r'(?!' + LET + r')')
    return [m for m in pat.finditer(line) if m.start() >= start]

def find_occ(lines, refs, chap, verse, token, nth):
    """-> (line index, start, end) of the nth occurrence of token inside verse (chap, verse), or None"""
    k = 0
    for i, r in enumerate(refs):
        if r != (chap, verse): continue
        for m in _matches(lines[i], token):
            if k == nth: return i, m.start(), m.end()
            k += 1
    return None

def context(line, s, e, n=12):
    return line[max(0, s-n):s], line[e:e+n]

def apply_patches(books):
    log = []
    if not PATCH_JSON.exists(): return log
    patches = json.loads(PATCH_JSON.read_text())
    byname = {(b['dir'], b['name']): b for b in books}
    # apply later occurrences first inside the same verse+token so earlier indexes stay valid
    order = sorted(range(len(patches)), key=lambda i: (patches[i]['dir'], patches[i]['book'], patches[i]['ch'], patches[i]['v'], patches[i]['before'], -patches[i]['nth']))
    refcache = {}
    for i in order:
        p = patches[i]; rec = dict(p)
        if p['action'] != 'apply':
            rec['status'] = {'confirm': "CONFIRMED (Schmidt's own printed form, kept)", 'uncertain': 'UNCERTAIN (not changed)', 'skip': 'SKIPPED'}.get(p['action'], p['action']); log.append(rec); continue
        b = byname.get((p['dir'], p['book']))
        if b is None: rec['status'] = 'NOT APPLIED (book not found)'; log.append(rec); continue
        lines = b['lines']
        refs = line_refs(lines)
        hit = find_occ(lines, refs, p['ch'], p['v'], p['before'], p['nth'])
        if not hit: rec['status'] = 'NOT APPLIED (token not found at that place)'; log.append(rec); continue
        li, s, e = hit
        cb, ca = context(lines[li], s, e)
        if cb != p['ctx_before'] or ca != p['ctx_after']:
            rec['status'] = 'NOT APPLIED (context changed)'; rec['found_ctx'] = [cb, ca]; log.append(rec); continue
        new = p['after']
        L = lines[li]
        if new == '' and s == 0:
            # repeated fragment at the start of a line (page/column top): drop it, move its following punctuation to the end of the previous text line
            pj = next((j for j in range(li-1, -1, -1) if lines[j] and lines[j].strip() and not lines[j].startswith('<!--')), None)
            from latinlib import fold
            if pj is None or not p.get('prev') or not fold(re.sub(r'[^\w]+$', '', lines[pj])).endswith(fold(p['prev'])):
                rec['status'] = 'NOT APPLIED (previous line does not end with the word the fragment repeats)'; log.append(rec); continue
            rest = L[e:]
            if rest[:1] in (',', ';', ':', '.') and not re.search(r'[,;:.!?)]\s*$', lines[pj]):
                lines[pj] = lines[pj].rstrip() + rest[:1]; rest = rest[1:]
            elif rest[:1] in (',', ';', ':', '.'): rest = rest[1:]
            lines[li] = rest.lstrip(); rec['status'] = 'APPLIED'; log.append(rec); continue
        if new == '':
            # delete token and one adjoining space
            if s > 0 and L[s-1] == ' ': s -= 1
            elif L[e:e+1] == ' ': e += 1
            # a repeated fragment that carried the same punctuation as its predecessor: "moritur, ritur, & qui" -> "moritur, & qui"
            if s > 0 and L[s-1] in ',;:.' and L[e:e+1] == L[s-1]: e += 1
            lines[li] = L[:s] + L[e:]
        else: lines[li] = L[:s] + new + L[e:]
        rec['status'] = 'APPLIED'; log.append(rec)
    log.sort(key=lambda r: r.get('n', 0))
    return log

def write_log(log, md_path, tsv_path):
    c = collections.Counter(r['status'].split(' (')[0] for r in log)
    with open(tsv_path, 'w') as f:
        f.write('n\tstatus\tsource\tbook\tref\tphys\tbefore\tafter\tconfidence\tnote\n')
        for r in log:
            f.write('\t'.join(str(x) for x in (r.get('n',''), r['status'], r.get('source',''), r['book'], f"{r['ch']}:{r['v']}", r.get('phys',''), r['before'], r['after'] if r['action']=='apply' else '', r.get('confidence',''), (r.get('note','') or '').replace('\t',' ').replace('\n',' '))) + '\n')
    out = ['# Validation patches (dictionary check -> targeted Gemini page check)', '',
           'Applied by `scripts/validation_patches.py` from `scripts/build_all.py` after the Corrigenda; patch list in `notes/validation_patches.json`. A rebuild re-applies every entry. Machine-readable log: `notes/validation_patches_applied.tsv`.', '',
           '; '.join(f'{k}: {v}' for k, v in sorted(c.items())), '']
    for r in log:
        out.append(f"- #{r.get('n','')} {r['book']} {r['ch']}:{r['v']} (phys {r.get('phys','')}) [{r['status']}] source={r.get('source','')} conf={r.get('confidence','')}: `{r['before']}` -> `{r['after'] if r['action']=='apply' else r['before']}`" + (f" — {r['note']}" if r.get('note') else ''))
    Path(md_path).write_text('\n'.join(out) + '\n')
