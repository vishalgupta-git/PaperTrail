from dataclasses import dataclass,field
from schema import Receipt

TOTAL_TOLERENCE =0.02


@dataclass
class ValidationReport:
    receipt : Receipt
    checks : dict = field(default_factory=dict)
    needs_review : list = field(default_factory=list)


def _total_add_up(r:Receipt):
    if r.total is None:
        return False
    line_sum = sum(i.price for i in r.items if i.price is not None)
    excepted = line_sum + (r.tax or 0) + (r.service_charge or 0)
    if excepted == 0:
        return False
    return abs(excepted - r.total) <=TOTAL_TOLERENCE *r.total

def validate(receipt :Receipt)-> ValidationReport:
    report = ValidationReport(receipt=receipt)

    totals_ok = _total_add_up(receipt)
    report.checks['total_add_up'] = totals_ok

    if not totals_ok:
        for name in ('subtotal','total'):
            if getattr(receipt,name) is not None:
                report.needs_review.append(name)
    return report


if __name__ == "__main__":
    import sys
    from extract import extract

    rep = validate(extract(sys.argv[1]))
    print("Checks:", rep.checks)
    print("Needs review:", rep.needs_review)
