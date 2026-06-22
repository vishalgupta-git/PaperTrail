from paddleocr import PaddleOCR
from dataclasses import dataclass

import logging
import warnings

warnings.filterwarnings('ignore')
logging.getLogger('paddlex').setLevel(logging.ERROR)
logging.getLogger('paddleocr').setLevel(logging.ERROR)

@dataclass
class OCRResults:
    text:str
    mean_confidence:float
    blocks:list

_reader = None

def _get_reader():
    global _reader
    if _reader is None:
        _reader = PaddleOCR(lang='en', use_textline_orientation=True, device='gpu')
    return _reader


def run_ocr(image_path:str):
    reader = _get_reader()
    detections = reader.ocr(str(image_path))

    res = detections[0] if detections else None
    texts = res['rec_texts'] if res else []
    scores = res['rec_scores'] if res else []
    blocks = [(t, float(s)) for t, s in zip(texts, scores)]

    full_text = "\n".join(text for text,_ in blocks)
    mean_conf = sum(conf for _,conf in blocks) / len(blocks) if blocks else 0.0

    return OCRResults(full_text, mean_conf, blocks)


if __name__ == "__main__":
    import sys
    result = run_ocr(sys.argv[1])
    print(result.text)

