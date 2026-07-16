import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile

from extract import ExtractionError, extract
from validate import validate

app = FastAPI(title="Document Extractor")


@app.get("/")
def root():
    return "Welcome"


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/extract")
def extract_endpoint(file: UploadFile = File(...)):
    suffix = Path(file.filename or "upload").suffix

    with tempfile.NamedTemporaryFile(suffix=suffix) as tmp:
        tmp.write(file.file.read())
        tmp.flush()
        try:
            receipt = extract(tmp.name)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except ExtractionError as e:
            raise HTTPException(status_code=502, detail=str(e))

    report = validate(receipt)
    return {
        "data": report.receipt.model_dump(),
        "checks": report.checks,
        "needs_review": report.needs_review,
    }
