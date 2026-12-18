from schema import LineItem, Receipt, clean_no


def test_clean_no_passes_through_numbers():
    assert clean_no(5) == 5
    assert clean_no(5.5) == 5.5
    assert clean_no(None) is None


def test_clean_no_strips_currency_formatting():
    assert clean_no("1,234.50") == 1234.5
    assert clean_no("$12.00") == 12.0


def test_clean_no_rejects_garbage():
    assert clean_no("abc") is None
    assert clean_no("") is None


def test_clean_no_dot_thousands_separator_quirk():
    # Indonesian receipts print 60.000 for 60000; clean_no reads it as 60.0.
    # Self-cancelling in eval (both sides clean identically) but documented here.
    assert clean_no("60.000") == 60.0


def test_receipt_coerces_string_numbers():
    r = Receipt(merchant="Cafe", subtotal="1,000", tax="$1.50", total="1001.50")
    assert r.subtotal == 1000.0
    assert r.tax == 1.5
    assert r.total == 1001.5


def test_receipt_defaults():
    r = Receipt()
    assert r.merchant is None
    assert r.items == []
    assert r.total is None


def test_receipt_unparseable_number_becomes_none():
    assert Receipt(total="N/A").total is None


def test_line_item_only_needs_name():
    item = LineItem(name="Americano")
    assert item.quantity is None and item.price is None
