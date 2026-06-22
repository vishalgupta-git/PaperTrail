import pdfplumber
from pathlib import Path
from dataclasses import dataclass

from ocr import run_ocr,OCRResults


@dataclass
class IngestResult:
    text:str
    source:str 
    confidence :float


def _pdf_text(file_path : str ) -> str:
    with pdfplumber.open(file_path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
    
def ingest(file_path:str) -> IngestResult:
    """
    Takes Files  
    """
    ext = Path(file_path).suffix.lower()
    if ext ==".pdf":
        text = _pdf_text(file_path)

        if len(text.strip())>20:
            return IngestResult(text,source="digital_pdf",confidence=1.0)
        # TODO image-only pdf

    res : OCRResults = run_ocr(file_path)
    return IngestResult(text=res.text,source="ocr",confidence=res.mean_confidence)





if __name__ =="__main__":
    import sys
    out = ingest(sys.argv[1])
    print(f"[{out.source}] confidence={out.confidence:.2f}\n{out.text[:800]}")
