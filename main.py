import os, re, sqlite3, hashlib, io
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
import fitz
from PIL import Image
import pytesseract

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(APP_DIR, "invoices.db"))
app = FastAPI(title="Civic Invoice Guard", version="1.0.0")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT, digest TEXT UNIQUE, filename TEXT,
        vendor TEXT, invoice_number TEXT, invoice_date TEXT, total REAL,
        status TEXT, created_at TEXT)""")
    return con

def extract_text(data: bytes, filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "pdf":
        doc = fitz.open(stream=data, filetype="pdf")
        text = "\n".join(page.get_text("text") for page in doc)
        if text.strip(): return text
        return "\n".join(pytesseract.image_to_string(Image.open(io.BytesIO(page.get_pixmap(matrix=fitz.Matrix(2, 2)).pil_tobytes(format="png")))) for page in doc)
    if ext in {"png", "jpg", "jpeg", "tif", "tiff", "bmp"}:
        return pytesseract.image_to_string(Image.open(io.BytesIO(data)))
    if ext in {"txt", "csv"}: return data.decode("utf-8", errors="ignore")
    raise HTTPException(400, "Upload a PDF, image, TXT, or CSV invoice.")

def money(s):
    try: return float(re.sub(r"[^\d.-]", "", s.replace(",", "")))
    except Exception: return None

def parse_invoice(text):
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines() if x.strip()]
    joined = "\n".join(lines)
    def find(pattern):
        m = re.search(pattern, joined, re.I | re.M)
        return m.group(1).strip(" :-#") if m else None
    vendor = next((x for x in lines[:8] if len(x) > 2 and not re.search(r"invoice|bill to|tax invoice|date", x, re.I)), None)
    number = find(r"(?:invoice\s*(?:number|no\.?|#|id)|inv(?:oice)?\s*(?:no\.?|#))\s*[:#-]?\s*([A-Z0-9][A-Z0-9/_-]{2,})")
    date = find(r"(?:invoice\s*date|date)\s*[:#-]?\s*((?:\d{1,2}[/-]){2}\d{2,4}|\d{4}-\d{2}-\d{2})")
    total_raw = find(r"(?<!sub )\b(?:grand\s*total|amount\s*due|total\s*due|invoice\s*total|total)\b\s*[:₹$€£ ]+\s*([₹$€£]?\s*[\d,]+(?:\.\d{2})?)")
    subtotal_raw = find(r"\bsub\s*total\b\s*[:₹$€£ ]+\s*([₹$€£]?\s*[\d,]+(?:\.\d{2})?)")
    tax_raw = find(r"\b(?:tax|gst|vat)\b\s*[:₹$€£ ]+\s*([₹$€£]?\s*[\d,]+(?:\.\d{2})?)")
    total = money(total_raw) if total_raw else None
    subtotal = money(subtotal_raw) if subtotal_raw else None
    tax = money(tax_raw) if tax_raw else None
    items, in_table = [], False
    for line in lines:
        if re.search(r"description.*(qty|quantity).*(amount|total)|item.*qty", line, re.I):
            in_table = True
            continue
        if in_table:
            if re.search(r"subtotal|grand total|amount due|invoice total", line, re.I):
                in_table = False
                continue
            m = re.match(r"(.{3,45}?)\s+(\d+(?:\.\d+)?)\s+(?:[₹$€£]\s*)?([\d,]+(?:\.\d{2})?)$", line)
            if m: items.append({"description":m.group(1).strip(),"quantity":float(m.group(2)),"amount":money(m.group(3))})
    warnings = []
    missing = [k for k,v in {"vendor":vendor,"invoice_number":number,"invoice_date":date,"total":total}.items() if v is None]
    if missing: warnings.append("Missing or uncertain fields: " + ", ".join(missing))
    if total is not None and subtotal is not None and tax is not None and abs(subtotal + tax - total) > 0.02:
        warnings.append("Arithmetic mismatch: subtotal + tax does not equal total.")
    if not items: warnings.append("No line items confidently detected; verify manually.")
    if total is not None and total <= 0: warnings.append("Invoice total is not positive.")
    safe = not warnings and bool(number) and bool(vendor) and total is not None
    return {"vendor":vendor,"invoice_number":number,"invoice_date":date,"line_items":items,"subtotal":subtotal,"tax":tax,"total":total,"warnings":warnings,"decision":"BASIC CHECKS PASSED — HUMAN APPROVAL REQUIRED" if safe else "HUMAN REVIEW REQUIRED","extracted_text":joined[:12000]}

@app.get("/", response_class=HTMLResponse)
def home(): return HTML

@app.get("/health")
def health(): return {"status":"ok","service":"civic-invoice-guard"}

@app.post("/api/invoices")
async def upload_invoice(file: UploadFile = File(...)):
    data = await file.read()
    if not data: raise HTTPException(400, "The uploaded file is empty.")
    if len(data) > 12 * 1024 * 1024: raise HTTPException(413, "Maximum upload size is 12 MB.")
    digest = hashlib.sha256(data).hexdigest()
    con = db()
    prior = con.execute("SELECT id,filename,vendor,invoice_number,total FROM invoices WHERE digest=?", (digest,)).fetchone()
    if prior:
        con.close()
        return JSONResponse({"duplicate":True,"previous":dict(prior),"decision":"HUMAN REVIEW REQUIRED","warnings":["Exact duplicate file detected. Do not process it again."]})
    try:
        result = parse_invoice(extract_text(data, file.filename or "invoice.pdf"))
    except HTTPException:
        con.close(); raise
    except Exception as e:
        con.close()
        raise HTTPException(422, "Could not read this invoice. Try a clearer PDF/image or text export.") from e
    con.execute("INSERT INTO invoices(digest,filename,vendor,invoice_number,invoice_date,total,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (digest,file.filename,result["vendor"],result["invoice_number"],result["invoice_date"],result["total"],result["decision"],datetime.utcnow().isoformat()))
    con.commit(); con.close()
    result["duplicate"] = False
    return result

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Civic Invoice Guard</title>
<style>
:root{font-family:Inter,system-ui;color:#172033;background:#f4f7fb}*{box-sizing:border-box}body{margin:0}header{background:#101d35;color:white;padding:22px max(22px,calc((100% - 1040px)/2));display:flex;justify-content:space-between;align-items:center}.brand{font-weight:800;font-size:20px}.tag{font-size:12px;color:#b9c8e0}main{max-width:1040px;margin:42px auto;padding:0 22px}.hero h1{font-size:clamp(28px,5vw,42px);letter-spacing:-1.5px;margin:0 0 10px}.hero p{color:#64748b;max-width:680px;line-height:1.6}.panel{background:white;border:1px solid #e1e8f0;border-radius:18px;padding:26px;margin-top:28px;box-shadow:0 8px 30px #1b31500b}.drop{border:2px dashed #b8c7d8;border-radius:14px;padding:38px 18px;text-align:center;background:#f9fbfe}.drop strong{display:block;font-size:17px;margin-bottom:8px}.drop p{color:#64748b;margin:0 0 16px}button,.filebtn{border:0;border-radius:9px;background:#2457d6;color:white;padding:11px 17px;font-weight:700;cursor:pointer}.filebtn{display:inline-block}.muted{color:#718096;font-size:13px}.result{display:none;margin-top:24px}.decision{padding:15px 18px;border-radius:12px;font-weight:800}.safe{background:#e8f7ef;color:#147342}.review{background:#fff4df;color:#925500}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:18px 0}.field{background:#f7f9fc;padding:13px;border-radius:10px}.field small{display:block;color:#718096;margin-bottom:5px}.field input{width:100%;border:1px solid #dbe3ed;border-radius:7px;padding:8px;font:inherit}table{width:100%;border-collapse:collapse;margin-top:12px}th,td{text-align:left;border-bottom:1px solid #e7edf4;padding:10px 7px;font-size:14px}th{color:#607086}.warn{color:#925500;background:#fff8eb;padding:10px;border-radius:8px;margin:7px 0;font-size:14px}pre{white-space:pre-wrap;max-height:180px;overflow:auto;background:#f7f9fc;padding:12px;border-radius:9px;font-size:12px}footer{text-align:center;color:#8290a2;font-size:12px;padding:34px}.spinner{display:none;color:#2457d6;margin-top:12px}@media(max-width:600px){.grid{grid-template-columns:1fr}main{margin-top:26px}.panel{padding:17px}}
</style></head><body><header><div class="brand">◈ Civic Invoice Guard</div><div class="tag">Invoice risk screening · MVP</div></header><main><section class="hero"><h1>Review invoices before you pay.</h1><p>Extract key invoice details, check basic arithmetic and duplicate uploads, and flag uncertain documents for human review. This tool supports decisions—it never authorizes payments.</p></section>
<section class="panel"><div class="drop"><strong>Upload an invoice</strong><p>PDF, JPG, PNG, TXT or CSV · Maximum 12 MB</p><label class="filebtn" for="file">Choose file</label><input id="file" type="file" accept=".pdf,.png,.jpg,.jpeg,.txt,.csv" hidden><div id="filename" class="muted" style="margin-top:12px">No file selected</div><div style="margin-top:18px"><button id="go" disabled>Analyze invoice</button></div><div class="spinner" id="loading">Reading invoice and checking fields…</div></div>
<div class="result" id="result"><div id="decision" class="decision"></div><h3>Extracted details <span class="muted">· editable for review</span></h3><div class="grid" id="fields"></div><h3>Line items</h3><div id="items"></div><h3>Review notes</h3><div id="warnings"></div><details style="margin-top:16px"><summary>Extracted source text</summary><pre id="source"></pre></details><p class="muted">Always verify the original invoice and supplier details before payment. “Safe to approve” is a screening result, not payment authorization.</p></div></section></main><footer>Civic Invoice Guard · Human-in-the-loop invoice screening</footer>
<script>
const file=document.getElementById('file'),go=document.getElementById('go');file.onchange=()=>{document.getElementById('filename').textContent=file.files[0]?.name||'No file selected';go.disabled=!file.files.length};
go.onclick=async()=>{const fd=new FormData();fd.append('file',file.files[0]);document.getElementById('loading').style.display='block';document.getElementById('result').style.display='none';go.disabled=true;try{const r=await fetch('/api/invoices',{method:'POST',body:fd});const d=await r.json();if(!r.ok)throw Error(d.detail||'Upload failed');render(d)}catch(e){alert(e.message)}finally{document.getElementById('loading').style.display='none';go.disabled=false}};
function render(d){const el=document.getElementById('result');el.style.display='block';const dec=document.getElementById('decision');const checksPassed=!d.duplicate&&!(d.warnings?.length);dec.className='decision '+(checksPassed?'safe':'review');dec.textContent=d.duplicate?'DUPLICATE · HUMAN REVIEW REQUIRED':(checksPassed?'BASIC CHECKS PASSED · HUMAN APPROVAL REQUIRED':'HUMAN REVIEW REQUIRED');const fields=[['Vendor',d.vendor],['Invoice number',d.invoice_number],['Invoice date',d.invoice_date],['Subtotal',d.subtotal],['Tax',d.tax],['Total',d.total]];const esc=s=>String(s??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));document.getElementById('fields').innerHTML=fields.map(([k,v])=>'<label class="field"><small>'+k+'</small><input value="'+esc(v)+'" aria-label="'+k+'"></label>').join('');document.getElementById('items').innerHTML=d.line_items?.length?'<table><thead><tr><th>Description</th><th>Qty</th><th>Amount</th></tr></thead><tbody>'+d.line_items.map(x=>'<tr><td>'+esc(x.description)+'</td><td>'+esc(x.quantity)+'</td><td>'+esc(x.amount)+'</td></tr>').join('')+'</tbody></table>':'<p class="muted">No line items confidently detected.</p>';document.getElementById('warnings').innerHTML=d.warnings?.length?d.warnings.map(x=>'<div class="warn">⚠ '+esc(x)+'</div>').join(''):'<p>No automated checks raised a warning.</p>';document.getElementById('source').textContent=d.extracted_text||'';el.scrollIntoView({behavior:'smooth',block:'start'})}
</script></body></html>"""
