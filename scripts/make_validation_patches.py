#!/usr/bin/env python3
"""Turn validation/work/targets.json + ocr/work/validation_gemini/p*.json (+ Tesseract-agreement free fixes) into notes/validation_patches.json
(read by scripts/validation_patches.py during build_all.py).  No API calls."""
import json, re, glob, collections, sys
from pathlib import Path
sys.path.insert(0, "/workspace/schmidt-latin-bible/validation")
from latinlib import fold
from rapidfuzz.distance import Levenshtein
sys.path.insert(0, "/workspace/schmidt-latin-bible/validation")
import oracle
BASE = Path("/workspace/schmidt-latin-bible")
T = json.load(open(BASE/"validation/work/targets.json")); free = set(T["free_fix_ids"])
res = {}; meta = {}
for f in glob.glob(str(BASE/"ocr/work/validation_gemini/p*.json")):
    d = json.load(open(f))
    for r in d["results"]: res[r["id"]] = r; meta[r["id"]] = d["phys_page"]
OKCHARS = re.compile(r"^[A-Za-zÀ-ÿÆæŒœ' \-]+$")
def plausible(before, after):
    a = after.replace(" ", ""); b = before
    d = Levenshtein.distance(fold(a), fold(b))
    return d <= max(3, int(len(b)*0.5)) and bool(OKCHARS.match(after))
def tess_has(phys, tok):
    try: txt = fold(open(BASE/f"ocr/work/tess/p{phys}.txt", errors="replace").read())
    except Exception: return False
    return fold(tok) in set(re.findall(r"[a-z]+", txt))
PUNCT = re.compile(r'^[\s,.;:!?()\[\]"«»]+|[\s,.;:!?()\[\]"«»]+$')
def norm_after(before, pf):
    pf = PUNCT.sub("", pf.strip())
    if "-" in pf and "-" not in before: pf = pf.replace("-", "")
    return pf
atoms_needed = set()
for t in T["targets"]:
    r = res.get(t["id"])
    if r and r["found_on_page"] and r["confidence"] != "low" and not r["ocr_correct"]:
        pf = norm_after(t["before"], (r.get("printed_form") or "").replace("\u017f", "s"))
        for a in re.split(r"[ \-]", pf):
            if a: atoms_needed.add(a)
VALID = oracle.valid_atoms(atoms_needed)
def after_ok(before, pf, conf):
    if pf.startswith("-") or pf.endswith("-"): return False, "after ends with a hyphen (catchword/line-break fragment)"
    for a in re.split(r"[ \-]", pf):
        if not a: continue
        if a in VALID: continue
        if a[:1].isupper() and before[:1].isupper() and conf == "high" and a.count("f") <= before.count("f"): continue
        return False, f"corrected form '{a}' is not accepted by the dictionaries"
    return True, ""
import itertools
_tc = {}
def tess_set(phys):
    if phys not in _tc:
        try: _tc[phys] = set(re.findall(r"[a-z]+", fold(open(BASE/f"ocr/work/tess/p{phys}.txt", errors="replace").read())))
        except Exception: _tc[phys] = set()
    return _tc[phys]
def evidence(t, after):
    ev = []
    b = t["before"]; fa = fold(after.replace(" ", ""))
    if t["auto_guess"] and fold(t["auto_guess"].replace(" ", "")) == fa: ev.append("dictionary-neighbour")
    atoms = [fold(a) for a in re.split(r"[ \-]", after) if a]
    ts = tess_set(t["phys"])
    if atoms and all(a in ts for a in atoms) and fold(after) != fold(b): ev.append("tesseract-has-it")
    fb = fold(b)
    pos = [i for i, c in enumerate(fb) if c == "f"]
    if pos and len(pos) <= 8:
        for r_ in range(1, len(pos) + 1):
            if any(fold(after).replace(" ", "") == "".join("s" if i in sub else c for i, c in enumerate(fb)) for sub in itertools.combinations(pos, r_)): ev.append("long-s f->s"); break
    if " " in after and after.replace(" ", "") == b: ev.append("word-split")
    a0 = after.replace(" ", ""); n_ = len(b)
    for k in range(2, 9):
        for i in range(0, n_ - k + 1):
            if b[:i] + b[i+k:] == a0 and (b[i:i+k] == b[max(0, i-k):i] or b[i:i+k] == b[i+k:i+2*k] or (i + k <= n_ and b[i:i+k][-3:] == a0[max(0, i-3):i][-3:] and len(b[i:i+k]) >= 3)):
                ev.append("repeated-fragment removed"); break
        else: continue
        break
    if t["kind"] == "non-word" and Levenshtein.distance(fold(b), fold(a0)) <= 1 and a0.lower() != b.lower(): ev.append("single-letter edit")
    return ev
patches = []; stats = collections.Counter()
for t in T["targets"]:
    p = dict(dir=t["dir"], book=t["book"], ch=t["ch"], v=t["v"], phys=t["phys"], page=t["page"], before=t["before"], nth=t["nth"],
             ctx_before=t["ctx_before"], ctx_after=t["ctx_after"], kind=t["kind"], auto_guess=t["auto_guess"], prev=t["prev"], nxt=t["nxt"], source="", confidence="", note="", action="skip", after="")
    i = t["id"]
    if i in free:
        g = t["auto_guess"]; g = g[:1].upper() + g[1:] if t["before"][:1].isupper() else g
        p.update(action="apply", after=g, source="tesseract-agreement", confidence="tesseract+dictionary", note="Tesseract draft reads this word; strict bigram check against neighbours")
        stats["free_fix"] += 1
    elif i in res:
        r = res[i]; pf = norm_after(t["before"], (r.get("printed_form") or "").replace("\u017f", "s"))
        p.update(source="gemini-3.8-flash", confidence=r["confidence"], note=(r.get("note") or "").strip())
        fb_ = fold(t["before"]); pv_ = fold(t["prev"] or "")
        frag_ctx = bool(pv_) and pv_.endswith(fb_) and len(pv_) > len(fb_) and t["ctx_before"] == "" and t["ctx_after"][:1] in " ,;:."
        frag_note = re.search(r"continu|previous page|from previous|carried over|catchword|top of|top left|top line|first word|completing|preceding page", (r.get("note") or ""), re.I)
        slip = lambda a, b: any(b == "".join("s" if i in sub else c for i, c in enumerate(a)) for k_ in range(1, min(len([c for c in a if c == "f"]), 6) + 1) for sub in itertools.combinations([i for i, c in enumerate(a) if c == "f"], k_))
        if r["found_on_page"] and r["confidence"] != "low" and frag_ctx and frag_note:
            p.update(action="apply", after="", evidence=["repeated line-start fragment of the previous word"]); stats["applied_delete_fragment"] += 1; stats["applied_delete_fragment_via_note"] += 1; patches.append(p); continue
        if r["ocr_correct"] and pf and fold(pf) != fold(t["before"]) and not slip(pf, t["before"]):
            r = dict(r); r["ocr_correct"] = False     # Gemini contradicted itself: trust the printed_form it gave
        if not r["found_on_page"] or r["confidence"] == "low":
            p["action"] = "uncertain"; stats["uncertain_low_or_notfound"] += 1
        elif r["ocr_correct"] or pf == t["before"]:
            p["action"] = "confirm"; stats["confirmed_" + ("odd_form" if t["kind"] == "non-word" else "real_word_ok")] += 1
            p["tesseract_agrees"] = tess_has(t["phys"], t["before"])
            if t["kind"] == "non-word": stats["confirmed_odd_form_tesseract_agrees" if p["tesseract_agrees"] else "confirmed_odd_form_gemini_only"] += 1
        elif pf and fold(pf) == fold(t["before"]) and not pf.endswith("-"):
            if r["confidence"] == "high": p.update(action="apply", after=pf, note=(p["note"] + " | diacritic/accent-only difference").strip(" |")); stats["applied_accent_only"] += 1
            else: p["action"] = "uncertain"; stats["uncertain_accent_only"] += 1
        elif pf == "":
            fb = fold(t["before"]); pv = fold(t["prev"] or ""); nx = fold(t["nxt"] or "")
            frag = (pv.endswith(fb) and len(pv) > len(fb)) or (nx.startswith(fb) and len(nx) > len(fb))
            ca0 = t["ctx_after"][:1]; cb = t["ctx_before"]
            spaced = (cb == "" and ca0 in " ,;:.") or ((cb[-1:] in (" ", "")) and (ca0 in (" ", "") or (ca0 in ",;:." and cb.rstrip()[-1:] == ca0)))
            if r["confidence"] == "high" and frag and spaced: p.update(action="apply", after=""); stats["applied_delete_fragment"] += 1
            else: p["action"] = "uncertain"; p["note"] = (p["note"] + " | deletion not accepted (not a clean repeated fragment)").strip(" |"); stats["uncertain_delete"] += 1
        elif plausible(t["before"], norm_after(t["before"], pf)):
            pf2 = norm_after(t["before"], pf); ok, why = after_ok(t["before"], pf2, r["confidence"])
            ev = evidence(t, pf2)
            if ok and t["kind"] != "non-word" and pf2.count("f") > t["before"].count("f"): ok, why = False, "change adds an f (long-s/f confusion risk)"
            if ok and not ev: ok, why = False, "single-source change (Gemini only; no dictionary/Tesseract support)"
            if ok and t["kind"] != "non-word" and not ({"dictionary-neighbour", "word-split", "long-s f->s"} & set(ev)): ok, why = False, "word was already a real Latin word; change not supported by the dictionary neighbour"
            if ok: p.update(action="apply", after=pf2, evidence=ev); stats["applied_gemini"] += 1
            else: p["action"] = "uncertain"; p["note"] = (p["note"] + " | " + why).strip(" |"); p["gemini_printed_form"] = pf; stats["uncertain_failed_dictionary_guard"] += 1
        else:
            p["action"] = "uncertain"; p["note"] = (p["note"] + " | implausible change: " + pf).strip(" |"); p["gemini_printed_form"] = pf; stats["uncertain_implausible"] += 1
    else:
        p["action"] = "skip"; p["note"] = "not checked (page not processed)"; stats["not_checked"] += 1
    patches.append(p)
for n, p in enumerate(patches, 1): p["n"] = n
json.dump(patches, open(BASE/"notes/validation_patches.json", "w"), ensure_ascii=False, indent=1)
# allowlist of forms whose EVERY flagged occurrence was confirmed as printed (non-word kind only)
byform = collections.defaultdict(list)
for p in patches:
    if p["kind"] == "non-word": byform[p["before"].lower()].append(p["action"])
allow = sorted(f for f, a in byform.items() if all(x == "confirm" for x in a))
byform2 = collections.defaultdict(list)
for p in patches:
    if p["kind"] == "non-word": byform2[p["before"].lower()].append(p["action"] == "confirm" and p.get("tesseract_agrees", False))
allow_strict = sorted(f for f, a in byform2.items() if all(a))
open(BASE/"validation/confirmed_schmidt_spellings_strict.txt", "w").write("\n".join(allow_strict) + "\n")
bf3 = collections.defaultdict(list)
for p in patches:
    if p["kind"] != "non-word": bf3[p["before"].lower()].append(p["action"])
open(BASE/"validation/verified_real_words.txt", "w").write("\n".join(sorted(f for f, a in bf3.items() if all(x == "confirm" for x in a))) + "\n")
open(BASE/"validation/confirmed_schmidt_spellings.txt", "w").write("\n".join(allow) + "\n")
print(dict(stats), "allowlist forms", len(allow))
