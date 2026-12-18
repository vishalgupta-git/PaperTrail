import json

from eval import gt_total, num_match


def test_num_match_exact_and_tolerance():
    assert num_match(100.0, 100.0)
    assert num_match(100.0, 101.9)  # within 2%
    assert not num_match(100.0, 103.0)


def test_num_match_none_never_matches():
    assert not num_match(None, 100.0)
    assert not num_match(100.0, None)
    assert not num_match(None, None)


def test_gt_total_reads_cord_ground_truth(tmp_path):
    gt = tmp_path / "x.gt.json"
    gt.write_text(json.dumps({"total": {"total_price": "1,000"}}))
    assert gt_total(gt) == 1000.0


def test_gt_total_missing_total(tmp_path):
    gt = tmp_path / "x.gt.json"
    gt.write_text(json.dumps({"menu": []}))
    assert gt_total(gt) is None
