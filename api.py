from fastapi import FastAPI,UploadFile,File
from pathlib import Path
import tempfile
from validate import validate
from extract import extract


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
        receipt = extract(tmp.name)
        report = validate(receipt)

        return {
            'data' : report.receipt.model_dump(),
            'checks' : report.checks,
            'need_review' : report.needs_review,
        }
