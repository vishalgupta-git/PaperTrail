import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from extract import ExtractionError, extract
from schema import Receipt
from validate import validate

app = FastAPI(title="PaperTrail", description="Receipt image → schema-validated JSON via a local vision-LLM")


class ExtractResponse(BaseModel):
    data: Receipt
    checks: dict[str, bool]
    needs_review: list[str]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/extract", response_model=ExtractResponse)
def extract_endpoint(file: UploadFile = File(...)) -> ExtractResponse:  # noqa: B008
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
    return ExtractResponse(
        data=report.receipt,
        checks=report.checks,
        needs_review=report.needs_review,
    )
