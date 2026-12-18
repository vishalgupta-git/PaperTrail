from schema import LineItem, Receipt
from validate import _totals_add_up, validate


def receipt(items=(), tax=None, service=None, total=None, subtotal=None):
    return Receipt(
        items=[LineItem(name=f"item{i}", price=p) for i, p in enumerate(items)],
        tax=tax,
        service_charge=service,
        total=total,
        subtotal=subtotal,
    )


def test_totals_reconcile_within_tolerance():
    assert _totals_add_up(receipt(items=[10.0, 5.0], tax=1.5, total=16.5))
    # 2% tolerance absorbs rounding
    assert _totals_add_up(receipt(items=[10.0, 5.0], tax=1.5, total=16.8))


def test_totals_mismatch_fails():
    assert not _totals_add_up(receipt(items=[10.0, 5.0], tax=1.5, total=99.0))


def test_missing_total_fails():
    assert not _totals_add_up(receipt(items=[10.0]))


def test_no_priced_items_or_tax_fails():
    # expected sum of 0 can't confirm anything
    assert not _totals_add_up(receipt(total=10.0))


def test_items_with_none_prices_are_skipped():
    r = receipt(items=[10.0], total=10.0)
    r.items.append(LineItem(name="no price"))
    assert _totals_add_up(r)


def test_validate_flags_fields_on_mismatch():
    report = validate(receipt(items=[10.0], subtotal=10.0, total=99.0))
    assert report.checks["totals_add_up"] is False
    assert report.needs_review == ["subtotal", "total"]


def test_validate_passes_clean_receipt():
    report = validate(receipt(items=[10.0], tax=1.0, total=11.0))
    assert report.checks["totals_add_up"] is True
    assert report.needs_review == []
