"""Small reusable dictionary oracle (Whitaker's Words + Clementine vocab + Collatinus), same tiers as validate.py."""
import re, os, subprocess, collections, pathlib, tempfile
from latinlib import *
HERE = pathlib.Path(__file__).resolve().parent
WW = HERE/'ww-ada'
_clem = None; _coll = None
def clem():
    global _clem
    if _clem is None:
        _clem = collections.Counter()
        for f in (HERE/'clem/src/utf8').glob('*.lat'):
            for w in TOKEN_RE.findall(f.read_text(encoding='utf-8', errors='replace')):
                for p in re.split(r"[-'’\u2010]", w): _clem[fold(p)] += 1
    return _clem
def _whit_known(cands):
    cands = sorted(set(c for c in cands if c))
    if not cands: return {}
    with tempfile.TemporaryDirectory() as td:
        inp = pathlib.Path(td)/'i.txt'; outp = pathlib.Path(td)/'o.txt'; inp.write_text('\n'.join(cands)+'\n')
        env = dict(os.environ, WHITAKERS_WORDS_DATADIR=str(WW))
        subprocess.run([str(WW/'bin/words'), str(inp), str(outp)], cwd=WW, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        unk = set()
        for ln in outp.read_text(errors='replace').splitlines():
            m = re.match(r'^(\S+)\s+=+\s+UNKNOWN', ln)
            if m: unk.add(m.group(1).lower())
    return {c: (c not in unk) for c in cands}
def _coll_known(c):
    global _coll
    if _coll is None:
        from pycollatinus import Lemmatiseur
        _coll = Lemmatiseur()
    try: return next(iter(_coll.lemmatise(c)), None) is not None
    except Exception: return False
def _tier_cands(atom, tier):
    ligs = lig_variants(atom)
    if tier == 0: return ligs
    if tier == 1:
        out = []
        for c in ligs:
            out += strip_enclitic(c)
            if c.endswith('q') and len(c) > 2: out += [c[:-1], c+'ue']
        return out
    out = []
    for c in ligs[:4]: out += orth_variants(c)
    for c in ligs[:2]:
        for st in strip_enclitic(c): out += [st] + orth_variants(st)
    return out
def valid_atoms(atoms):
    """-> set of atoms (as given) that the dictionaries accept"""
    atoms = set(atoms); ok = set(); left = set(atoms); wk = {}
    for tier in (0, 1, 2):
        cl = {a: _tier_cands(a, tier) for a in left}
        wk.update(_whit_known([c for v in cl.values() for c in v if c not in wk]))
        for a, v in cl.items():
            if any(wk.get(c) or clem().get(fold(c), 0) > 0 for c in v): ok.add(a)
        left -= ok
    for a in sorted(left):
        for c in _tier_cands(a, 0) + _tier_cands(a, 1):
            if len(c) >= 2 and _coll_known(c): ok.add(a); break
    return ok
if __name__ == '__main__':
    import sys
    print(valid_atoms(sys.argv[1:]))
