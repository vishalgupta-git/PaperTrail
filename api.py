from fastapi import FastAPI,UploadFile,File
from pathlib import Path
import tempfile
from ingest import ingest
from validate import validate
from extract import extract_receipt


app =FastAPI(title='Document Extractor')

@app.get('/')
def _():
    return 'Welcome'


@app.get("/health")
def health()->dict:
    return {'status':'ok'}


@app.post('/extract')
async def extract_endpoint(file : UploadFile = File(...)):
    suffix = Path(file.filename or "upload").suffix

    with tempfile.NamedTemporaryFile(delete=True,suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp.flush()
        ing = ingest(tmp.name)
        receipt = extract_receipt(ing.text)
        report = validate(receipt,ing.confidence)

        return {
            'data' : report.receipt.model_dump(),
            'source' : ing.source,
            'checks' : report.checks,
            'confidence' : report.confidence,
            'need_review' : report.needs_review,
        }
        