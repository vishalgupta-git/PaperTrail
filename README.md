# PaperTrail

**Document → structured JSON extraction for receipts, with a confidence layer that flags low-trust fields for human review.**

PaperTrail takes a receipt image and returns clean, schema-validated JSON — merchant, line items, subtotal, tax, total — served over a FastAPI endpoint. It's a **pipeline** project: it orchestrates pretrained models rather than training one, and the interesting engineering is in *how* the pieces are combined and *how confident* the output is.

---

## The key design decision: image-only VLM beats OCR-hybrid

The obvious approach is OCR the receipt to text, then hand that text to an LLM. PaperTrail started there (PaddleOCR → LLM on the extracted text) and it works — but it inherits every OCR mistake.

I tested three extraction strategies:

- **Text-LLM** — PaddleOCR text → LLM. Baseline.
- **Hybrid** — receipt image *and* the OCR text, both fed to a vision-LLM.
- **Image-only** — the receipt image alone fed to a vision-LLM (Qwen2.5-VL), decoded straight into the schema.

**Image-only won.** The hybrid was *worse* than image-only: the noisy OCR text anchored the model to its own mistakes — splitting wrapped line-item names ("Mozarella Hot" + "Dog" instead of one item), scrambling item order, and dropping a multilingual merchant name entirely because English-only OCR returned nothing for it. Given a capable vision model, **noisy OCR is a liability, not a help.**

So PaperTrail's architecture uses the image for extraction and demotes OCR to a **confidence signal** — a second read that runs in parallel and never enters the extraction prompt. (The OCR-confidence wiring is in progress; see roadmap.)

---

## Architecture

```
  receipt image
      │
      ▼
  extract ──────────► Qwen2.5-VL (image-only) ──► Receipt
      │                  schema-constrained JSON, temperature 0
      ▼
  validate ─────────► totals reconcile? · needs_review[]
      │                  (planned: parallel PaddleOCR as a per-field
      │                   confidence signal — never in the prompt)
      ▼
  FastAPI /extract ─► JSON
```

- **Schema-constrained decoding** — the vision model is constrained to a Pydantic `Receipt` schema (`format=Receipt.model_json_schema()`), so output is always valid JSON, never free text that needs regex rescue.
- **Confidence layer** — a value is only trustworthy if it holds up: line items + tax + service charge must reconcile with the printed total, and fields that fail are surfaced in `needs_review` instead of being silently trusted. OCR corroboration as an independent second read is the next layer (in progress).

---

## Results

Evaluated on the [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) receipt benchmark.

| Extraction strategy | Total-field accuracy |
|---|---|
| Text-LLM (PaddleOCR → LLM) | 55% |
| Hybrid (image + OCR text) | worse than image-only (see above) |
| Image-only VLM (Qwen2.5-VL) | _<!-- run eval.py and fill in the measured number; do not estimate -->_ |

> Current eval scores only the printed total (matched within a 2% tolerance). A field-level upgrade (per-field accuracy + line-item precision/recall/F1, the metrics the CORD/Donut papers report) is on the roadmap.

---

## Tech stack

Python · [Ollama](https://ollama.com) (Qwen2.5-VL) · Pydantic · FastAPI · PaddleOCR (planned confidence signal) · Hugging Face `datasets` (CORD-v2)

---

## Run it

```bash
git clone https://github.com/vishalgupta-git/PaperTrail.git
cd PaperTrail
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# pull a vision model (3b fits ~16GB unified / small GPUs; 7b is more accurate)
ollama pull qwen2.5vl:3b

cp .env.example .env      # set OLLAMA_VLM_MODEL, and OLLAMA_HOST if using a remote Ollama
```

**Extract a single receipt:**
```bash
python extract.py path/to/receipt.png
```

**Serve the API:**
```bash
uvicorn api:app --reload
# POST an image to /extract
```

**Run the evaluation:**
```bash
python load_data.py -e 20   # export N CORD samples to samples/cord/
python eval.py
```

---

## Status & roadmap

PaperTrail is an active project. Landed: the pipeline (extract → validate → API) and the CORD evaluation harness. In progress:

- Field-level evaluation (per-field accuracy, line-item F1) to replace total-only exact-match.
- Per-field confidence mapped back to the source region, plus a Streamlit review UI that highlights `needs_review` fields.
- Tests + CI.

---

## Notes

- Models are **pretrained** — this project is about extraction-pipeline engineering and evaluation, not model training.
- CORD-v2 is CC-BY-4.0; credit to Naver Clova.
