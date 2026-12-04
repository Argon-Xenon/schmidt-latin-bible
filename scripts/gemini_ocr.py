#!/usr/bin/env python3
"""Pilot: Schmidt 1708 Latin Bible, John. Tesseract draft + gemini-3.8-flash correction.
Reads GEMINI_API_KEY from env; never prints it. One JSON per page (resumable)."""
import json, os, sys, time, threading
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from google import genai
from google.genai import types
from PIL import Image

BASE = Path("/workspace/schmidt-latin-bible")
SRC = BASE/"scans/orig"; TESS = BASE/"ocr/work/tess"; JPG = BASE/"ocr/work/jpeg"
OUT = BASE/"ocr/work/gemini"; LOG = OUT/"usage.jsonl"
MODEL = "gemini-3.8-flash"; PRICE_IN, PRICE_OUT = 0.75, 3.75; CREDIT = 0.005
LOCK = threading.Lock()

SCHEMA = {"type":"object","properties":{
 "page_type":{"type":"string","enum":["body","title","errata","other"]},
 "running_header":{"type":"string"},"printed_page_number":{"type":"string"},
 "signature":{"type":"string"},"catchword":{"type":"string"},
 "text":{"type":"string"},
 "chapter_summary":{"type":"string"},
 "marginal_letters":{"type":"array","items":{"type":"string"}},
 "quality":{"type":"string","enum":["good","uncertain","damaged"]},
 "notes":{"type":"string"}},
 "required":["page_type","text","quality"]}

PROMPT = """You are an expert transcriber of early modern Latin printing. The image is a page of Sebastian Schmidt's Latin Bible, Biblia Sacra sive Testamentum Vetus et Novum ex linguis originalibus in linguam Latinam translatum (Argentorati: Spoor, 1708, Editio secunda), New Testament, Gospel of John ("EV. JOHANNIS"). Roman type, TWO COLUMNS of text per page, with a column of marginal cross-references outside each column.

Produce a DIPLOMATIC transcription of the BIBLE TEXT ONLY:
- Read the LEFT column top to bottom, then the RIGHT column top to bottom. Never interleave columns.
- Keep Schmidt's spelling exactly as printed: u/v, i/j, ae/oe ligatures as printed (æ, œ), accents (e.g. veró, quód, Mosè, Jesu), capitalization, punctuation (colons, semicolons, commas, & ampersands, ; before direct speech), and abbreviations. Do NOT modernize or correct anything.
- The old long s (ſ) must be written as plain s (Christus, not Chriftus). Tesseract usually misreads long s as f: whenever the draft shows f where the image has long s, use s.
- Verse numbers are printed in the text as "1.", "2." etc. Start each verse on its own line, beginning with the number and a period exactly as printed, e.g. "19. Et hoc est ...". A verse continuing from the previous page (no number at the top) is written as a line without a number.
- Paragraph breaks: where the printer starts a new indented paragraph (a partition/section break, often with a larger initial or a new line starting with a verse number after a short last line), insert ONE BLANK LINE before that verse. Otherwise no blank lines.
- Italic words in parentheses, e.g. (erat), (hæc est), keep exactly as printed with the parentheses. Do not mark italics otherwise.
- Small bracketed letters inside the text, like [a] [b] [c], are references to the margin. KEEP them where they appear, as printed in square brackets. Do NOT transcribe the marginal cross-reference column itself (the small abbreviated Scripture references like "Matt. 3, 11." beside the columns); list only the letters seen in the margins in marginal_letters.
- Chapter headings: write as "## CAPUT I" (using the printed Roman numeral exactly as printed, e.g. CAPUT IIX if printed so). The book title "SANCTUM EVANGELIUM secundùm JOANNEM" write as "# SANCTUM EVANGELIUM secundùm JOANNEM" when it appears. Preserve printed forms.
- The italic chapter summary directly under a chapter heading ("Partes habet ..." with "à v. N" references) is NOT part of the text: do not put it in text. Put its transcription in chapter_summary and, in text, put the single line "{summary omitted}" at the place where it stood.
- Do NOT include the running header (EV. JOHANNIS, Cap. ...), printed page number, signature mark (a 2, b 4), or catchword (small word at the bottom right) in text; put them in running_header, printed_page_number, signature, catchword (empty string if absent).
- Ornaments/headpieces: omit (mention in notes if present). 
- SHARED PAGES: if the page also contains the end of another book (e.g. the end of Luke's Gospel, or the beginning of ACTA APOSTOLORUM), transcribe ONLY the Gospel of John text; in notes say what you excluded.
- If a word is truly unreadable write [?]. Set quality to "good", "uncertain" (several doubtful readings) or "damaged".
- Return JSON only.

Page hint: {hint}
Physical page id: {n}

--- Tesseract draft (rough guide; columns are mixed up and ſ is usually misread as f; trust the image) ---
{draft}
--- end draft ---
"""

def longs(t):
    if not t: return t
    return (t.replace("\u017f","s").replace("\uFB05","st").replace("\uFB06","st"))

def jpeg(n):
    d = JPG/f"{n}.jpg"
    if d.exists(): return d
    im = Image.open(SRC/f"{n:08d}.jpg").convert("RGB")
    im.save(d,"JPEG",quality=90); return d

def run(client, n, hint):
    outp = OUT/f"p{n}.json"
    if outp.exists(): return
    draft = (TESS/f"p{n}.txt").read_text(errors="replace")
    prompt = PROMPT.replace("{hint}",hint).replace("{n}",str(n)).replace("{draft}",draft)
    cfg = types.GenerateContentConfig(temperature=0.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        response_mime_type="application/json", response_json_schema=SCHEMA)
    last=None
    for att in range(1,6):
        try:
            r = client.models.generate_content(model=MODEL, contents=[types.Content(role="user",parts=[
                types.Part.from_bytes(data=jpeg(n).read_bytes(), mime_type="image/jpeg"),
                types.Part.from_text(text=prompt)])], config=cfg)
            um = r.usage_metadata
            inp = int(um.prompt_token_count or 0); out=int(um.candidates_token_count or 0)
            th = int(getattr(um,"thoughts_token_count",0) or 0)
            usd = inp/1e6*PRICE_IN + (out+th)/1e6*PRICE_OUT
            d = json.loads(r.text)
            for k in ("text","running_header","catchword","signature","notes","chapter_summary"):
                if isinstance(d.get(k),str): d[k]=longs(d[k])
            d["phys_page"]=n
            d["_meta"]={"model":MODEL,"input_tokens":inp,"output_tokens":out,"thoughts_tokens":th,
              "usd":usd,"credits":usd/CREDIT,"ts":datetime.now(timezone.utc).isoformat(),"attempt":att}
            outp.write_text(json.dumps(d,ensure_ascii=False,indent=1))
            with LOCK:
                with LOG.open("a") as f: f.write(json.dumps({"page":n,"status":"ok",**d["_meta"]})+"\n")
            return
        except Exception as e:
            last=e; time.sleep(min(30,3*2**att))
    with LOCK:
        with LOG.open("a") as f: f.write(json.dumps({"page":n,"status":"fail","err":type(last).__name__})+"\n")

if __name__=="__main__":
    a,b = int(sys.argv[1]), int(sys.argv[2])
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    def hint(n):
        if n==1530: return "Page shares the END of Luke (verses 24:51-53) at top, then the book heading SANCTUM EVANGELIUM secundùm JOANNEM and CAPUT I of John with its summary. Transcribe only John."
        if n==1565: return "Page has the end of John (chapter 21, verses 15-25), then the heading ACTA APOSTOLORUM and Acts 1 start. Transcribe ONLY John (up to and including John 21:25 'Amen.'); exclude Acts."
        return "body text of the Gospel of John"
    with ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv)>3 else 4) as ex:
        list(ex.map(lambda n: run(client,n,hint(n)), range(a,b+1)))
