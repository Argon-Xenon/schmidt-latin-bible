#!/usr/bin/env python3
"""Visual-review patch step (v1.2), applied inside build_all.py after the validation patches, so a rebuild re-applies every change.
Patch list: notes/review_patches.json (written by review/make_review_patches.py from the reviewer's decisions after looking at the page images).
Same addressing as validation_patches.json: dir, book, ch, v, before (as in the build after the validation patches), nth, ctx_before/ctx_after, after
('' = delete a repeated fragment; 'prev' = the word the fragment repeats at the end of the previous line).
Disable with APPLY_REVIEW_PATCHES=0."""
import json, collections
from pathlib import Path
import validation_patches as VP
BASE = Path("/workspace/schmidt-latin-bible")
REVIEW_JSON = BASE/"notes/review_patches.json"

def apply_patches(books):
    if not REVIEW_JSON.exists(): return []
    old = VP.PATCH_JSON
    VP.PATCH_JSON = REVIEW_JSON
    try: log = VP.apply_patches(books)
    finally: VP.PATCH_JSON = old
    return log

def write_log(log, md_path, tsv_path):
    c = collections.Counter(r['status'].split(' (')[0] for r in log)
    with open(tsv_path, 'w') as f:
        f.write('n\tstatus\tgroup\tid\tbook\tref\tphys\tbefore\tafter\tnote\n')
        for r in log:
            f.write('\t'.join(str(x) for x in (r.get('n',''), r['status'], r.get('group',''), r.get('id',''), r['book'], f"{r['ch']}:{r['v']}", r.get('phys',''), r['before'], r['after'], (r.get('note','') or '').replace('\t',' ').replace('\n',' '))) + '\n')
    out = ['# Visual-review patches (v1.2)', '',
           'Every entry was decided by looking at the page scan (second-model visual review, no Gemini calls). Applied by `scripts/review_patches.py` from `scripts/build_all.py` after the validation patches; patch list in `notes/review_patches.json`. A rebuild re-applies every entry. Machine-readable log: `notes/review_patches_applied.tsv`.', '',
           '; '.join(f'{k}: {v}' for k, v in sorted(c.items())), '']
    for r in log:
        out.append(f"- #{r.get('n','')} [{r.get('group','')} {r.get('id','')}] {r['book']} {r['ch']}:{r['v']} (phys {r.get('phys','')}) [{r['status']}] `{r['before']}` -> `{r['after'] if r['after'] else '(deleted)'}`" + (f" — {r['note']}" if r.get('note') else ''))
    Path(md_path).write_text('\n'.join(out) + '\n')
