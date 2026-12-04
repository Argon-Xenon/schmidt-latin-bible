#!/usr/bin/env python3
"""Targeted Gemini check of dictionary-flagged tokens: ONE call per page (page image + the flagged tokens on it with verse context).
Resumable (ocr/work/validation_gemini/p{N}.json), per-call usage log (usage.jsonl, same fields as the OCR runs), hard credit cap, stops on 402/quota.
GEMINI_API_KEY from env, never printed."""
import json, os, sys, time, threading, argparse, collections
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from google import genai
from google.genai import types
from PIL import Image

BASE = Path("/workspace/schmidt-latin-bible")
SRC = BASE/"scans/orig"; JPG = BASE/"ocr/work/jpeg"
OUT = BASE/"ocr/work/validation_gemini"; LOG = OUT/"usage.jsonl"; FAILS = OUT/"failures.jsonl"
MODEL = "gemini-3.8-flash"; PRICE_IN, PRICE_OUT = 0.75, 3.75; CREDIT = 0.005
CAP_CREDITS = 500.0; SOFT_STOP = 494.0     # stop launching new calls at 494 so in-flight calls cannot push past the 500 cap
LOCK = threading.Lock(); STOP = threading.Event()
OUT.mkdir(parents=True, exist_ok=True)

SCHEMA = {"type":"object","properties":{"results":{"type":"array","items":{"type":"object","properties":{
  "id":{"type":"integer"},
  "found_on_page":{"type":"boolean"},
  "printed_form":{"type":"string"},
  "ocr_correct":{"type":"boolean"},
  "confidence":{"type":"string","enum":["high","medium","low"]},
  "note":{"type":"string"}},
  "required":["id","found_on_page","printed_form","ocr_correct","confidence"]}}},
  "required":["results"]}

PROMPT = """You are an expert reader of early modern Latin printing. The image is one page of Sebastian Schmidt's Latin Bible (Biblia Sacra, Argentorati: Spoor, 1708): Roman type, TWO COLUMNS per page, with a narrow column of marginal Scripture references outside the columns (ignore those). Phys. page {n}.

An automatic OCR of this book produced the text below, and a dictionary check flagged some words in it as possibly misread. For each flagged item, look at the page image, find that passage, and tell me what is ACTUALLY PRINTED there.

Rules:
- TRANSCRIBE, DO NOT MODERNIZE OR CORRECT. If the printed word is a strange form, a printer's misspelling, a Hebrew-style name, or a coinage (e.g. Jehudæ, Schelomoh, clanxit), report it exactly as printed. Keep Schmidt's spelling: æ and œ ligatures as printed (œ in cœlum, cœcus is different from æ in quæ, tenebræ), accents (à, è, ò, ù, ô...), capitals, i/j and u/v as printed, "&", the abbreviation -q for -que (e.g. itaq, regnareq), small-capital words in ALL CAPITALS (DEUS, JEHOVAH).
- The old long s (ſ) must be written as plain s (printed "ſuper" -> "super"). It is never an f. If the OCR shows f where the printed letter is a long s (a letter with no crossbar on the left, only a nub), write s. A true f has a full crossbar.
- Typical OCR faults to look for: long s read as f; a syllable at the end of a line repeated by mistake (e.g. "propter pter", "Filius lius", where only the first is printed) - in that case printed_form is "" (empty: nothing printed there); two words run together or joined; a wrong letter (n/u, c/e, i/l, m/in, rn/m); letters dropped or doubled; a stray tilde or accent.
- Each item gives: id, the OCR token (between ⟦ ⟧ in the context), and the verse context from the OCR text (the OCR context may itself contain other errors; judge only the marked token).
- printed_form: the exact printed text that corresponds to the OCR token's place - possibly several words (e.g. "descenderunt ad"), or "" if the OCR token is spurious (nothing printed there). Use the same capitalization as printed.
- ocr_correct: true ONLY if printed_form is identical to the OCR token (apart from long s = s). If the page truly prints the odd form the OCR gave, ocr_correct is true.
- found_on_page: false if you cannot find that passage on this page (it may be on the facing page); then use confidence low.
- confidence: high = clearly legible; medium = fairly sure; low = unclear, damaged or guessing.
- note: very short, only if useful (e.g. "printed as shown, a Hebrew name", "line-end fragment repeated", "long s").

Items:
{items}

Return JSON only: {{"results":[{{"id":..,"found_on_page":..,"printed_form":"..","ocr_correct":..,"confidence":"..","note":".."}}, ...]}} with one entry per item id.
"""

def jpeg(n):
    d = JPG/f"{n}.jpg"
    if d.exists(): return d
    im = Image.open(SRC/f"{n:08d}.jpg").convert("RGB")
    tmp = JPG/f"{n}.tmp.jpg"; im.save(tmp,"JPEG",quality=90); tmp.rename(d); return d

def log(rec):
    with LOCK:
        with LOG.open("a") as f: f.write(json.dumps(rec,ensure_ascii=False)+"\n")

def spent():
    t = 0.0
    if LOG.exists():
        for l in LOG.open():
            try: r = json.loads(l)
            except Exception: continue
            t += r.get("credits", 0) or 0
    return t
TOTAL = {"cr": 0.0}

def items_text(items):
    out = []
    for it in items:
        ref = f"{it['book']} {it['ch']}:{it['v']}" if it['ch'] else it['book']
        out.append(f"[id {it['id']}] ref: {ref}\n  OCR token: {it['before']}\n  context: {it['ctx']}")
    return "\n".join(out)

def run(client, n, items):
    outp = OUT/f"p{n}.json"
    if outp.exists() or STOP.is_set(): return
    if TOTAL["cr"] >= SOFT_STOP: STOP.set(); log({"page":n,"status":"CAP_REACHED","total_credits":TOTAL["cr"]}); return
    prompt = PROMPT.replace("{n}", str(n)).replace("{items}", items_text(items))
    cfg = types.GenerateContentConfig(temperature=0.0, thinking_config=types.ThinkingConfig(thinking_budget=0),
        response_mime_type="application/json", response_json_schema=SCHEMA)
    last = None
    for att in range(1, 6):
        if STOP.is_set(): return
        try:
            r = client.models.generate_content(model=MODEL, contents=[types.Content(role="user", parts=[
                types.Part.from_bytes(data=jpeg(n).read_bytes(), mime_type="image/jpeg"),
                types.Part.from_text(text=prompt)])], config=cfg)
            um = r.usage_metadata
            inp = int(um.prompt_token_count or 0); out = int(um.candidates_token_count or 0)
            th = int(getattr(um, "thoughts_token_count", 0) or 0)
            usd = inp/1e6*PRICE_IN + (out+th)/1e6*PRICE_OUT
            with LOCK: TOTAL["cr"] += usd/CREDIT
            fin = str(getattr(r.candidates[0], "finish_reason", "")) if r.candidates else ""
            try:
                d = json.loads(r.text); assert isinstance(d.get("results"), list)
            except Exception as e:
                log({"page":n,"status":"badjson","attempt":att,"finish":fin,"input_tokens":inp,"output_tokens":out,"usd":usd,"credits":usd/CREDIT}); last = e; time.sleep(2); continue
            d["phys_page"] = n; d["items"] = [it["id"] for it in items]
            d["_meta"] = {"model":MODEL,"input_tokens":inp,"output_tokens":out,"thoughts_tokens":th,"usd":usd,"credits":usd/CREDIT,"finish":fin,
                          "ts":datetime.now(timezone.utc).isoformat(),"attempt":att,"n_items":len(items)}
            tmp = OUT/f"p{n}.tmp"; tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1)); tmp.rename(outp)
            log({"page":n,"status":"ok",**d["_meta"]}); return
        except Exception as e:
            last = e
            msg = str(e)[:200].replace(os.environ.get("GEMINI_API_KEY", "@@"), "***")
            log({"page":n,"status":"error","attempt":att,"err":type(e).__name__,"msg":msg})
            if "402" in str(e)[:12] or "RESOURCE_EXHAUSTED" in str(e) or "quota" in str(e).lower():
                STOP.set(); log({"page":n,"status":"STOPPED_402"}); return
            time.sleep(min(60, 4*2**att))
    with LOCK:
        with FAILS.open("a") as f: f.write(json.dumps({"page":n,"err":str(last)[:200]})+"\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--threads", type=int, default=8); ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pages", nargs="*", type=int); a = ap.parse_args()
    T = json.load(open(BASE/"validation/work/targets.json"))
    free = set(T["free_fix_ids"]); byp = collections.defaultdict(list)
    for t in T["targets"]:
        if t["id"] in free: continue
        byp[t["phys"]].append(t)
    pages = sorted(byp) if not a.pages else [p for p in a.pages if p in byp]
    pages = sorted(pages, key=lambda p: (0 if any(t['kind']=='non-word' for t in byp[p]) else 1, p))   # pages with non-words first
    pages = [p for p in pages if not (OUT/f"p{p}.json").exists()]
    if a.limit: pages = pages[:a.limit]
    TOTAL["cr"] = spent()
    print(f"pages to do {len(pages)}; credits spent so far in this step {TOTAL['cr']:.1f}", flush=True)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    with ThreadPoolExecutor(a.threads) as ex:
        list(ex.map(lambda p: run(client, p, byp[p]), pages))
    print(f"done; credits this step {spent():.1f}; stopped={STOP.is_set()}", flush=True)
