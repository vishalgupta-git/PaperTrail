from ingest import ingest 
from extract import extract_receipt
from validate import validate,ValidationReport
from pathlib import Path
import json
from schema import clean_no

FOLDER_PATH = 'samples/cord'


def png_report(file_path)->ValidationReport:
    ing = ingest(file_path)
    text =extract_receipt(ing.text)
    return validate(text,ing.confidence)

def json_report(file_path)->float|None:
    with open(file_path) as p:
        rec = json.loads(p.read())
        total = rec.get('total',{}).get('total_price')
    return clean_no(total)

def measure_accuracy(predicted:ValidationReport,actual:float|None):
    if predicted.receipt.total == actual:
        return True 




if __name__ == '__main__':
 
    score = 0

    for img in Path(FOLDER_PATH).glob("*.png"):
        gt = img.with_name(f'{img.stem}.gt.json')
        if not gt.exists():
            print(f'Skipping {img}')
            continue
        score += 1 if measure_accuracy(png_report(img), json_report(gt)) else 0


        print(score)
