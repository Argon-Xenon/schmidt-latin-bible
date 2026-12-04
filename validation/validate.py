import pickle, re, subprocess, collections, pathlib, sys, os, json, time
from latinlib import *
D = pickle.load(open('work/tokens.pkl','rb'))
tokens = D['tokens']
HERE = pathlib.Path(__file__).resolve().parent
WW = HERE/'ww-ada'

# ---- Clementine vocabulary (second opinion) ----
clem = collections.Counter()
for f in (HERE/'clem/src/utf8').glob('*.lat'):
    for w in TOKEN_RE.findall(f.read_text(encoding='utf-8', errors='replace')):
        for p in re.split(r"[-'’\u2010]", w): clem[fold(p)] += 1
print('clementine vocab', len(clem), sum(clem.values()))

# ---- units ----
def unit_key(t):
    return t['raw']
unit_atoms = {}   # raw -> list of atom strings (raw pieces)
for t in tokens:
    r = t['raw']
    if r in unit_atoms: continue
    if t['parts']: unit_atoms[r] = [''.join(t['parts'])] + list(t['parts'])
    else: unit_atoms[r] = [r]
# NOTE: two tokens with same raw but different 'parts' (line-break join) share raw only if identical; fine.
atoms = set(a for v in unit_atoms.values() for a in v)
print('unique raw units', len(unit_atoms), 'atoms', len(atoms))

# ---- whitaker oracle ----
def whitaker_unknown(words, tag):
    words = sorted(set(words))
    if not words: return set()
    inp = HERE/f'work/ww_in_{tag}.txt'; outp = HERE/f'work/ww_out_{tag}.txt'
    inp.write_text('\n'.join(words)+'\n')
    env = dict(os.environ, WHITAKERS_WORDS_DATADIR=str(WW))
    subprocess.run([str(WW/'bin/words'), str(inp), str(outp)], cwd=WW, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    unk = set()
    for ln in outp.read_text(errors='replace').splitlines():
        m = re.match(r'^(\S+)\s+=+\s+UNKNOWN', ln)
        if m: unk.add(m.group(1).lower())
    nowords = [w for w in words if w not in unk]
    return unk

whit_checked = {}   # cand -> bool known
def whit_batch(cands, tag):
    new = [c for c in cands if c not in whit_checked and c]
    if new:
        chunks = [new[i:i+150000] for i in range(0, len(new), 150000)]
        for i, ch in enumerate(chunks):
            unk = whitaker_unknown(ch, f'{tag}_{i}')
            for c in ch: whit_checked[c] = (c not in unk)
    return

# Collatinus
coll = None
def coll_known(c):
    global coll
    if coll is None:
        from pycollatinus import Lemmatiseur
        coll = Lemmatiseur()
    try: return next(iter(coll.lemmatise(c)), None) is not None
    except Exception: return False
coll_cache = {}

def src_of(cand):
    """return source label if cand valid in a source already computed"""
    if whit_checked.get(cand): return 'whitaker'
    if clem.get(fold(cand), 0) > 0: return 'clementine'
    return None

# ---- atom resolution through tiers ----
atom_res = {}   # atom -> (tier, label, cand, source)
unresolved = set(atoms)
ALPHA = lambda s: re.sub(r'[^a-z]', '', s)

def tier_cands(atom, tier):
    ligs = lig_variants(atom)
    if tier == 0: return [('lig' if i == 0 else 'lig-alt', c) for i, c in enumerate(ligs)]
    if tier == 1:
        out = []
        for c in ligs:
            for st in strip_enclitic(c): out.append(('enclitic', st))
            if c.endswith('q') and len(c) > 2:
                out.append(('q-abbrev', c[:-1])); out.append(('q-abbrev', c + 'ue'))
        return out
    if tier == 2:
        out = []
        for c in ligs[:4]:
            for v in orth_variants(c): out.append(('orth', v))
        for c in ligs[:2]:
            for st in strip_enclitic(c):
                out.append(('encl+lig', st))
                for v in orth_variants(st): out.append(('encl+orth', v))
        return out

for tier in (0, 1, 2):
    cl = {a: tier_cands(a, tier) for a in unresolved}
    whit_batch([c for v in cl.values() for _, c in v], f't{tier}')
    for a, v in cl.items():
        for label, c in v:
            s = src_of(c)
            if s:
                # label: trivial normalisation if first (plain) candidate
                atom_res[a] = (tier, label, c, s); break
    unresolved -= set(atom_res)
    print('tier', tier, 'cands', len(whit_checked), 'unresolved atoms', len(unresolved)); sys.stdout.flush()

# Collatinus as 3rd opinion on residuals
t0 = time.time(); rescued = 0
for a in sorted(unresolved):
    cs = [c for _, c in tier_cands(a, 0)] + [c for _, c in tier_cands(a, 1)]
    for c in cs:
        if len(c) < 2: continue
        k = c in coll_cache and coll_cache[c] or coll_known(c)
        coll_cache[c] = k
        if k:
            atom_res[a] = (3, 'collatinus', c, 'collatinus'); rescued += 1; break
unresolved -= set(atom_res)
print('collatinus rescued', rescued, 'secs', round(time.time()-t0), 'still unresolved', len(unresolved))
pickle.dump({'atom_res': atom_res, 'unresolved': unresolved, 'whit_checked': whit_checked}, open('work/atom_res.pkl', 'wb'))
