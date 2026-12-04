"""Shared helpers: tokenizer + spelling normalisation for Schmidt 1708 validation. No network, no Gemini."""
import re, unicodedata, pathlib

LETTER = r"[^\W\d_]"
TOKEN_RE = re.compile(LETTER + r"+(?:[-'’\u2010]" + LETTER + r"+)*")
GREEK_HEB = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF\uFB1D-\uFB4F]")
LATIN_LET = re.compile(r"[A-Za-z\u00C0-\u024F]")
ROMAN_RE = re.compile(r"^[IVXLCDM]+$")
ROMAN_VAL = {'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000}

def roman(s):
    t = 0
    for i,c in enumerate(s):
        v = ROMAN_VAL[c]
        if i+1 < len(s) and ROMAN_VAL[s[i+1]] > v: t -= v
        else: t += v
    return t

def strip_marks(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def fold(s):
    """canonical key: lower, no diacritics, ae/oe, long-s, j->i, v->u"""
    s = unicodedata.normalize('NFC', s).lower()
    s = s.replace('ſ','s').replace('æ','ae').replace('œ','oe')
    s = strip_marks(s)
    return s.replace('j','i').replace('v','u')

# ---------------- candidate generation ----------------
def lig_variants(tok):
    s = unicodedata.normalize('NFC', tok).lower().replace('ſ','s').replace('j','i')
    outs = []
    for a, o in (('ae','oe'), ('e','e'), ('ae','ae'), ('oe','oe')):
        t = strip_marks(s.replace('æ', a).replace('œ', o))
        t = re.sub(r'[^a-z]', '', t)
        outs.append(t)
    # literal ae/oe sequences (no ligature in text): cross-variants of the first
    base = outs[0]
    for x in (base.replace('oe','ae'), base.replace('ae','oe'), base.replace('ae','e'), base.replace('oe','e')):
        outs.append(x)
    # ij -> ii / i
    outs += [x.replace('ii','i') for x in outs[:1] if 'ii' in x]
    seen, res = set(), []
    for x in outs:
        if x and x not in seen: seen.add(x); res.append(x)
    return res

ENCL = ('que','ne','ve')
CUM_STEMS = {'me','te','se','nobis','vobis','quo','qua','quibus','quacum'}
def strip_enclitic(w):
    out = []
    for e in ENCL:
        if w.endswith(e) and len(w) - len(e) >= 2: out.append(w[:-len(e)])
    if w.endswith('cum'):
        st = w[:-3]
        if st in CUM_STEMS or st in ('qui','quo','qua','nobis','vobis'): out.append(st)
    return out

PREFIX_ASSIM = [('adf','aff'),('adc','acc'),('adg','agg'),('adl','all'),('adp','app'),('adr','arr'),('ads','ass'),('adt','att'),
 ('adq','acq'),('adn','ann'),('inl','ill'),('inm','imm'),('inp','imp'),('inr','irr'),('inb','imb'),('conl','coll'),('conm','comm'),
 ('conr','corr'),('conp','comp'),('conb','comb'),('obc','occ'),('obf','off'),('obp','opp'),('subc','succ'),('subf','suff'),
 ('subg','sugg'),('subm','summ'),('subp','supp'),('subr','surr'),('exs','ex'),('abs','as'), ('dis','dif')]
def orth_variants(w):
    """single-rule old-spelling variants of an already-normalised (a-z) string"""
    v = []
    def add(x):
        if x != w and x not in v: v.append(x)
    if w.startswith('quum') or w.startswith('quom'): add('cum' + w[4:])
    if w.startswith('quu') : add('cu' + w[3:])
    # n before labial/velar
    for a,b in (('nq','mq'),('np','mp'),('nb','mb'),('nm','mm')): 
        if a in w: add(w.replace(a,b))
    if w == 'mi': add('mihi')
    if w.endswith('is') and len(w) > 4: add(w[:-2] + 'es')
    if w.endswith('es') and len(w) > 4: add(w[:-2] + 'is')
    if w.endswith('ii'): add(w[:-1])
    if w.endswith('ij'): add(w[:-1] + 'i')
    for a,b in PREFIX_ASSIM:
        if w.startswith(a): add(b + w[len(a):])
        if w.startswith(b): add(a + w[len(b):])
    if w.startswith('ex') and not w.startswith('exs'): add('exs' + w[2:])
    if re.search(r'ti[aeou]', w): add(re.sub(r'ti(?=[aeou])', 'ci', w))
    if re.search(r'ci[aeou]', w): add(re.sub(r'ci(?=[aeou])', 'ti', w))
    if 'y' in w: add(w.replace('y','i'))
    if 'ch' in w: add(w.replace('ch','c'))
    if 'th' in w: add(w.replace('th','t'))
    if 'ph' in w: add(w.replace('ph','f'))
    if w.startswith('h'): add(w[1:])
    elif w[:1] in 'aeiou': add('h' + w)
    if w.endswith('ae') : add(w[:-2] + 'e')
    if 'mpt' in w: add(w.replace('mpt','mt'))
    if 'mt' in w: add(w.replace('mt','mpt'))
    return v
