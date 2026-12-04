#!/usr/bin/env python3
"""Whole-Bible OCR, v2 prompt. Tesseract(lat) draft + gemini-3.8-flash correction.
Resumable (one JSON per page in ocr/work/gemini2), per-call cost log, hard cost stop.
GEMINI_API_KEY from env, never printed."""
import json, os, sys, time, threading, subprocess, argparse
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from google import genai
from google.genai import types
from PIL import Image

BASE = Path("/workspace/schmidt-latin-bible")
SRC = BASE/"scans/orig"; TESS = BASE/"ocr/work/tess"; JPG = BASE/"ocr/work/jpeg"
OUT = BASE/"ocr/work/gemini3_longs"; LOG = OUT/"usage.jsonl"; FAILS = OUT/"failures.jsonl"
MODEL = "gemini-3.8-flash"; PRICE_IN, PRICE_OUT = 0.75, 3.75; CREDIT = 0.005
CAP_USD = 0.75   # hard cap for this redo step: 150 credits   # 3000 credits total minus 48.1 pilot credits spent before the v2 log
LOCK = threading.Lock(); STOP = threading.Event()
TESSDATA = "/workspace/fontes-lutherani/tessdata"
for d in (OUT, TESS, JPG): d.mkdir(parents=True, exist_ok=True)

SCHEMA = {"type":"object","properties":{
 "page_type":{"type":"string","enum":["body","title","errata","blank","other"]},
 "running_header":{"type":"string"},"printed_page_number":{"type":"string"},
 "signature":{"type":"string"},"catchword":{"type":"string"},
 "text":{"type":"string"},
 "chapter_summaries":{"type":"string"},
 "marginal_letters":{"type":"array","items":{"type":"string"}},
 "quality":{"type":"string","enum":["good","uncertain","damaged"]},
 "notes":{"type":"string"}},
 "required":["page_type","text","quality"]}

PROMPT = """You are an expert transcriber of early modern Latin printing. The image is one page of Sebastian Schmidt's Latin Bible, Biblia Sacra sive Testamentum Vetus et Novum ex linguis originalibus in linguam Latinam translatum (Argentorati: Spoor, 1708, Editio secunda). Roman type, normally TWO COLUMNS of text per page, with small marginal cross-references outside the columns.

Produce a DIPLOMATIC transcription of the BIBLE TEXT of this page (all books and parts that appear on it):
- Read the LEFT column top to bottom, then the RIGHT column top to bottom. Never interleave columns.
- Copy exactly what is printed. Keep Schmidt's spelling (u/v, i/j), accents (veró/verò, Mosè, quód, cùm...), capitalization, punctuation (colons, semicolons, commas, & ampersands) and abbreviations. Do NOT modernize, correct or regularize anything, even apparent misprints.
- LIGATURES: write the ligatures exactly as printed. Look closely at each one: œ (as in cœlum, cœcus, cœpi, cœna, pœna, fœdus, fœmina, œconomia) is DIFFERENT from æ (as in quæ, tenebræ, Pharisæus, ætatem, hæc, præ, cæde). Never turn œ into æ or æ into œ by habit.
- The old long s (ſ) must be written as plain s (Christus, not Chriftus). Tesseract usually misreads long s as f: where the draft shows f but the image has long s, use s. Real f stays f.
- LONG S, CRITICAL: the long s (ſ) must ALWAYS be read as s, NEVER as f. In this printing long s appears at the start and middle of words (ſuper, ſicut, Jiſraël, Hieroſolymam, poſuit, ſanctus, ſunt, ſed, obſedit, vaſorum); plain round s appears only at word ends. A true f has a crossbar through BOTH sides of the stem, while ſ has a nub on the LEFT only. The Tesseract draft below turns almost every ſ into f, so do NOT copy f from the draft: check every f in the draft against the image and write s unless the crossbar clearly goes through both sides (e.g. facit, filius, fides, fecit, fructus, confirmo keep f). Never output Chriftus, fuper, ficut, Jifraël, Hierofolymam, fed, fuit for ſuper... forms; the correct Latin is Christus, super, sicut, Jisraël, Hierosolymam, sed.
- SMALL CAPITALS: divine names and some words are printed in small capitals (a full-size capital followed by smaller capitals), e.g. DEUS, DEI, DEO, DEUM, JEHOVAH, JESUS, JESUM, CHRISTUS, CHRISTI, DOMINUS, DOMINI. Write small-capital words in ALL CAPITALS exactly as printed (JEHOVAH DEUS, JESUS). Write ordinary capitalized words normally (Jesus, Deus, Ipsum). Decide for each occurrence by looking at the image; do not guess from other places.
- Verse numbers are printed in the text as "1.", "2." etc. Start each verse on its own line, beginning with the number exactly as printed (including a missing period if the period is missing). A verse that continues from the previous page (no number at the top of the column) is written as an unnumbered line. The first verse of a chapter is often printed without a number after a large decorative initial: write it without a number.
- Words hyphenated at the end of a line inside the page: join them into the whole word. If the LAST word at the bottom of the page (end of the right column) is hyphenated and continues on the next page, keep it as printed with its trailing hyphen (e.g. "Ex Na-").
- Paragraph breaks: where the printer starts a new indented paragraph (a partition/section break), insert ONE BLANK LINE before that verse. Otherwise no blank lines.
- Italic words in parentheses, e.g. (erat), (hæc est), and square brackets such as [quod est, ...], keep exactly as printed with their parentheses/brackets. Do not mark italics otherwise.
- Small bracketed letters inside the text, like [a] [b] [c], refer to the margin. KEEP them where they appear, as printed. Do NOT transcribe the marginal reference column itself (small abbreviated Scripture references like "Matt. 3, 11." or "Gen. 1, 3."); list only the marginal letters you saw in marginal_letters.
- HEADINGS: a book title in large display type (e.g. "GENESIS.", "SANCTUM EVANGELIUM secundùm JOANNEM", "PRAEFATIO", "ACTA APOSTOLORUM", "PSALMI") -> write one line "# " followed by the title exactly as printed. Chapter or psalm headings -> one line "## " followed by exactly what is printed, with the printed abbreviation, numeral form and punctuation: "CAP. II.", "CAPUT I.", "CAP. IIX.", "CAP. XIIX.", "PSALMUS I." Use CAPUT only where the page prints CAPUT; use CAP. where it prints CAP. Other printed sub-headings (Hebrew letter names in acrostics, psalm titles, section titles) -> "### " + as printed.
- The small italic paragraph under each chapter heading ("Partes habet ..." / "Hoc Capite ..." with "à v. N" references) is NOT part of the text: do not put it in text. Put its transcription in chapter_summaries (if several on the page, separate them with " || " and begin each with the chapter heading it belongs to) and, in text, put the single line "{summary omitted}" immediately after that chapter heading.
- Do NOT include the running header (e.g. "EV. JOHANNIS, Cap. XIX."), printed page number, signature mark (a 2, B b 3) or catchword (the small word at the bottom right) in text; put them in running_header, printed_page_number, signature, catchword (empty string if absent).
- Ornaments/headpieces/tailpieces: omit. If a page is blank or only a blank leaf, page_type "blank" and text "". Title pages and prefatory prose: transcribe all printed text line by line (page_type "title" for a title page), with no verse numbers.
- If Hebrew or Greek script appears, transcribe it in its own script if legible, otherwise write [Hebrew] or [Greek].
- If a word is truly unreadable write [?]. Set quality to "good", "uncertain" (several doubtful readings) or "damaged".
- Return JSON only.

Page hint: {hint}
Physical page id: {n}

--- Tesseract draft (rough guide; columns mixed up, long s misread as f, ligatures lost; trust the image) ---
{draft}
--- end draft ---
"""

def longs(t):
    if not t: return t
    return t.replace("\u017f","s").replace("\uFB05","st").replace("\uFB06","st")

def hint(n):
    if 3 <= n <= 10: return "front matter (title page, portrait, frontispiece or similar)"
    if 11 <= n <= 24: return "Praefatio (prefatory prose, no verse numbers)"
    if 25 <= n <= 1402: return "Old Testament / Apocrypha text, book and chapter as shown on the page"
    if 1403 <= n <= 1762: return "New Testament text; Revelation ends near the last pages with 'SOLI DEO GLORIA'"
    return "other"

def tess(n):
    p = TESS/f"p{n}.txt"
    if p.exists() and p.stat().st_size > 0: return p.read_text(errors="replace")
    f = SRC/f"{n:08d}.jpg"; tmp = TESS/f"tmp{n}_{threading.get_ident()}"
    env = dict(os.environ, TESSDATA_PREFIX=TESSDATA, OMP_THREAD_LIMIT="1")
    subprocess.run(["tesseract",str(f),str(tmp),"-l","lat","--psm","3"],env=env,capture_output=True)
    t = Path(str(tmp)+".txt")
    txt = t.read_text(errors="replace") if t.exists() else ""
    if t.exists(): t.rename(p)
    return txt

def jpeg(n):
    d = JPG/f"{n}.jpg"
    if d.exists(): return d
    im = Image.open(SRC/f"{n:08d}.jpg").convert("RGB")
    tmp = JPG/f"{n}.tmp.jpg"; im.save(tmp,"JPEG",quality=90); tmp.rename(d); return d

TOTAL = {"usd": 0.0}
def log(rec):
    with LOCK:
        with LOG.open("a") as f: f.write(json.dumps(rec,ensure_ascii=False)+"\n")

def run(client, n):
    outp = OUT/f"p{n}.json"
    if outp.exists() or STOP.is_set(): return  # redo output dir starts empty; old outputs untouched in gemini2
    if TOTAL["usd"] >= CAP_USD:
        STOP.set(); return
    draft = tess(n)
    prompt = PROMPT.replace("{hint}",hint(n)).replace("{n}",str(n)).replace("{draft}",draft)
    cfg = types.GenerateContentConfig(temperature=0.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        response_mime_type="application/json", response_json_schema=SCHEMA)
    last = None
    for att in range(1,7):
        if STOP.is_set(): return
        try:
            r = client.models.generate_content(model=MODEL, contents=[types.Content(role="user",parts=[
                types.Part.from_bytes(data=jpeg(n).read_bytes(), mime_type="image/jpeg"),
                types.Part.from_text(text=prompt)])], config=cfg)
            um = r.usage_metadata
            inp = int(um.prompt_token_count or 0); out = int(um.candidates_token_count or 0)
            th = int(getattr(um,"thoughts_token_count",0) or 0)
            usd = inp/1e6*PRICE_IN + (out+th)/1e6*PRICE_OUT
            with LOCK: TOTAL["usd"] += usd
            fin = str(getattr(r.candidates[0],"finish_reason","")) if r.candidates else ""
            try:
                d = json.loads(r.text)
            except Exception as e:
                log({"page":n,"status":"badjson","attempt":att,"finish":fin,"input_tokens":inp,"output_tokens":out,"usd":usd,"credits":usd/CREDIT})
                last = e; time.sleep(2); continue
            for k in ("text","running_header","catchword","signature","notes","chapter_summaries"):
                if isinstance(d.get(k),str): d[k] = longs(d[k])
            d["phys_page"] = n
            d["_meta"] = {"model":MODEL,"input_tokens":inp,"output_tokens":out,"thoughts_tokens":th,
              "usd":usd,"credits":usd/CREDIT,"finish":fin,"ts":datetime.now(timezone.utc).isoformat(),"attempt":att}
            tmp = OUT/f"p{n}.tmp"; tmp.write_text(json.dumps(d,ensure_ascii=False,indent=1)); tmp.rename(outp)
            log({"page":n,"status":"ok",**d["_meta"]})
            return
        except Exception as e:
            last = e
            msg = str(e)[:200].replace(os.environ.get("GEMINI_API_KEY","@@"),"***")
            log({"page":n,"status":"error","attempt":att,"err":type(e).__name__,"msg":msg})
            if "402" in str(e)[:12] or "RESOURCE_EXHAUSTED" in str(e) or "quota" in str(e).lower():
                STOP.set(); log({"page":n,"status":"STOPPED_402"}); return
            time.sleep(min(60,4*2**att))
    with LOCK:
        with FAILS.open("a") as f: f.write(json.dumps({"page":n,"err":str(last)[:200]})+"\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("pages",nargs="+",help="a-b ranges or single pages")
    ap.add_argument("--threads",type=int,default=8); a = ap.parse_args()
    pages = []
    for s in a.pages:
        if "-" in s: x,y = s.split("-"); pages += list(range(int(x),int(y)+1))
        else: pages.append(int(s))
    if LOG.exists():
        TOTAL["usd"] = sum(json.loads(l).get("usd",0) for l in LOG.read_text().splitlines() if l.strip())
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=150000))
    with ThreadPoolExecutor(a.threads) as ex: list(ex.map(lambda n: run(client,n), pages))
    print("finished; running usd %.4f credits %.1f stopped=%s" % (TOTAL["usd"],TOTAL["usd"]/CREDIT,STOP.is_set()))
