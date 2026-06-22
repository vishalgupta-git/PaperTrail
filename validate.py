from dataclasses import dataclass,field
import os
from schema import Receipt
from dotenv import load_dotenv

load_dotenv()

REVIEW_THRESHOLD = float(os.getenv('REVIEW_THRESHOLD',0.2))
TOTAL_TOLERENCE =0.02


@dataclass
class ValidationReport:
    receipt : Receipt
    checks : dict = field(default_factory=dict)
    confidence : dict = field(default_factory=dict)
    needs_review : list = field(default_factory=list)

    
def _total_add_up(r:Receipt):
    if r.total is None:
        return False
    line_sum = sum(i.price for i in r.items if i.price is not None)
    excepted = line_sum + (r.tax or 0) + (r.service_charge or 0)
    if excepted == 0:
        return False
    return abs(excepted - r.total) <=TOTAL_TOLERENCE *r.total

def validate(receipt :Receipt , ocr_confidence : float)-> ValidationReport:
    report = ValidationReport(receipt=receipt)

    totals_ok = _total_add_up(receipt)
    report.checks['total_add_up'] = totals_ok

    for name in ('merchant','subtotal','tax','service_charge','total'):
        value = getattr(receipt,name)
        conf = ocr_confidence if value is not None else 0.0

        if name in ('subtotal','total') and not totals_ok:
            conf *=0.5

        report.confidence[name] = round(conf,2)
        if value is not None and conf < REVIEW_THRESHOLD:
            report.needs_review.append(name)
    return report

def test():
    with open('samples/cord/test_0.gt.json')  as p :
        import json
        from extract import extract_receipt
        rec = extract_receipt(p.read())
        print(validate(rec,0.1))    

# test()


if __name__ == "__main__":
    import sys
    from ingest import ingest
    from extract import extract_receipt

    ing = ingest(sys.argv[1])
    rep = validate(extract_receipt(ing.text), ing.confidence)
    print("Checks:", rep.checks)
    print("Confidence:", rep.confidence)
    print("Needs review:", rep.needs_review)
