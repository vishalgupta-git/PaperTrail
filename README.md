<div align="center">

# 🧾 PaperTrail

**Receipt image → clean, schema-validated JSON — extracted by a local vision-LLM, with a confidence layer that flags low-trust fields for human review.**

[![CI](https://github.com/vishalgupta-git/PaperTrail/actions/workflows/ci.yml/badge.svg)](https://github.com/vishalgupta-git/PaperTrail/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Ollama](https://img.shields.io/badge/Ollama-local_inference-black?logo=ollama)](https://ollama.com)
[![Model](https://img.shields.io/badge/model-Qwen2.5--VL-blueviolet)](https://ollama.com/library/qwen2.5vl)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic v2](https://img.shields.io/badge/schema-Pydantic_v2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Dataset: CORD-v2](https://img.shields.io/badge/eval-CORD--v2-FF9D00?logo=huggingface&logoColor=white)](https://huggingface.co/datasets/naver-clova-ix/cord-v2)

*100% local — no cloud APIs, no per-request cost, receipts never leave your machine.*

</div>

---

## Why this exists

Every receipt-parsing tutorial does the same thing: OCR the image to text, throw the text at an LLM, hope for the best. PaperTrail started there too — and then measured its way out of it.

This repo is a **pipeline engineering** project: it orchestrates pretrained models rather than training one. The interesting work is in *which* architecture wins (measured, not assumed), *how* output is kept schema-clean, and *how much* each extracted field can be trusted.

```text
POST /extract  →  {
  "data":         { merchant, items[], subtotal, tax, service_charge, total },
  "checks":       { "totals_add_up": true },
  "needs_review": []
}
```

---

## 📊 Results at a glance

Measured on 18 scoreable receipts from the [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) test split (total-field accuracy, 2% tolerance; 2 of 20 exported samples have no printed total). All runs local on one machine (RTX 3060 Ti 8 GB · 6-core CPU), warm model, median per receipt. Raw run artifacts live in [`results/`](results/).

| Pipeline | Total-field accuracy | Median latency / receipt |
|---|---:|---:|
| PaddleOCR → text-LLM (llama3.1) — *baseline, retired* | 55% | — |
| Hybrid: image + OCR text → VLM — *tested, rejected* | worse than image-only | — |
| **Image-only VLM · qwen2.5vl:7b** | **83% (15/18)** | ~113 s (CPU)¹ |
| Image-only VLM · qwen2.5vl:3b | 78% (14/18) | ~78 s (CPU)¹ |

<sub>¹ Ollama 0.18 reserves a ~7.3 GB vision-encoder buffer for Qwen2.5-VL (any parameter size), which doesn't fit an 8 GB RTX 3060 Ti — both VLM runs fell back to CPU. On a ≥12 GB GPU or Apple Silicon the same extraction should be much faster (not measured).</sub>

**The speed price, paid knowingly** — raw OCR is orders of magnitude faster than a VLM:

| Engine (text out, not structured JSON) | Median / receipt |
|---|---:|
| PaddleOCR (GPU) | 0.24 s |
| EasyOCR (CPU) | 3.1 s |
| qwen2.5vl:7b — full structured extraction | ~113 s (CPU)¹ |

Where the misses happen is as informative as the hit rate: both VLM sizes occasionally **repeat digits** on Indonesian `.`-separated totals (7b read `176.000` as `1.6×10¹⁵`), and 3b sometimes returns `null` instead of guessing. These are exactly the failures the planned OCR confidence signal is meant to catch — a wildly out-of-range total is trivial to flag against a cheap second read.

> ⚠️ Current eval scores only the printed total. Field-level metrics (per-field accuracy, line-item precision/recall/F1 — what the CORD/Donut papers report) are the top roadmap item.

---

## 🔍 The design story: why OCR was demoted

### Round 1 — OCR → LLM (the obvious way)

v1 used **PaddleOCR** (evaluated **EasyOCR** too) to read the receipt, then passed the text to an LLM. It works — OCR runs in well under a second — but the LLM can only be as right as the OCR text it's fed. Every OCR mistake becomes an extraction mistake: **55%** total-field accuracy.

### Round 2 — three strategies, measured head-to-head

| Strategy | What the model sees | Outcome |
|---|---|---|
| Text-LLM | OCR text only | 55% — inherits every OCR error |
| Hybrid | image **and** OCR text | **worse than image-only** |
| **Image-only** | the image, nothing else | **winner** |

The hybrid result is the interesting one: adding OCR text to a vision model made it *worse*. The noisy text **anchored** the model to OCR's own mistakes — splitting wrapped line-item names ("Mozarella Hot" + "Dog" instead of one item), scrambling item order, and dropping a multilingual merchant name entirely because English-only OCR returned empty for it and the model deferred to the absent text.

### The verdict

> **Given a capable vision model, noisy OCR is a liability, not a help.**

So PaddleOCR/EasyOCR were dropped **from extraction** — knowingly trading away speed (0.24 s of OCR vs tens of seconds to minutes of VLM inference per receipt — two to three orders of magnitude) for accuracy (55% → 83%) and multilingual robustness. OCR isn't deleted, though: it's being repurposed as a **confidence signal** — an independent second read that runs in parallel and never enters the extraction prompt (in progress, see roadmap).

---

## 🏗 Architecture

```text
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

- **Schema-constrained decoding** — the model is constrained to the Pydantic `Receipt` schema (`format=Receipt.model_json_schema()`), so output is always valid JSON. No regex rescue, no "please respond in JSON" prayers.
- **Confidence layer** — a value is only trustworthy if it holds up: line items + tax + service charge must reconcile with the printed total; fields that fail land in `needs_review` instead of being silently trusted. OCR corroboration as an independent second read is the next layer.

---

## 🚀 Quickstart

```bash
git clone https://github.com/vishalgupta-git/PaperTrail.git
cd PaperTrail
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# pull a vision model (7b is more accurate; on <12 GB VRAM Ollama runs
# Qwen2.5-VL on CPU — see the Results footnote)
ollama pull qwen2.5vl:7b

cp .env.example .env   # set OLLAMA_VLM_MODEL, and OLLAMA_HOST if Ollama is remote
```

**Extract one receipt:**

```bash
python extract.py path/to/receipt.png
```

**Serve the API:**

```bash
uvicorn api:app --reload
curl -F "file=@receipt.png" http://127.0.0.1:8000/extract
```

**Reproduce the evaluation:**

```bash
python load_data.py -e 20                          # export N CORD samples
python eval.py --model qwen2.5vl:7b --out results/my-run.json
```

---

## 🛠 Tech stack

| Layer | Choice |
|---|---|
| Extraction | [Qwen2.5-VL](https://ollama.com/library/qwen2.5vl) via [Ollama](https://ollama.com) (local, zero-cost) |
| Schema & validation | Pydantic v2 · totals-reconciliation checks |
| API | FastAPI + Uvicorn |
| Confidence signal (planned) | PaddleOCR — parallel second read, never in the prompt |
| Evaluation | CORD-v2 via Hugging Face `datasets` · `eval.py` emits a `results.json` artifact |
| Testing | pytest · ruff · GitHub Actions |

---

## 🗺 Status & roadmap

**Landed:** image-only VLM pipeline (extract → validate → API) · CORD eval harness with `results.json` artifacts · schema-constrained decoding · pytest suite + GitHub Actions CI.

**In progress / next:**

- [ ] Field-level evaluation — per-field accuracy + line-item P/R/F1, replacing total-only scoring
- [ ] OCR as a per-field confidence signal mapped back to source regions (`unverified` ≠ `low_confidence`)
- [ ] Streamlit review UI highlighting `needs_review` fields

---

## 📝 Notes

- All models are **pretrained** — this project is about extraction-pipeline engineering and honest evaluation, not model training.
- [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) is CC-BY-4.0 — credit to Naver Clova.
- Licensed under [MIT](LICENSE).
