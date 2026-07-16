import json
from pathlib import Path

from extract import ExtractionError, extract
from schema import clean_no

FOLDER_PATH = "samples/cord"
TOLERANCE = 0.02


def gt_total(gt_path: Path) -> float | None:
    rec = json.loads(gt_path.read_text())
    return clean_no(rec.get("total", {}).get("total_price"))


def num_match(a: float | None, b: float | None, tol: float = TOLERANCE) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= tol * max(abs(a), abs(b))


if __name__ == "__main__":
    correct = 0
    scored = 0

    for img in sorted(Path(FOLDER_PATH).glob("*.png")):
        gt_file = img.with_name(f"{img.stem}.gt.json")
        if not gt_file.exists():
            print(f"{img.name}: skipped (no ground truth)")
            continue

        actual = gt_total(gt_file)
        if actual is None:
            print(f"{img.name}: skipped (ground truth has no total)")
            continue

        scored += 1
        try:
            predicted = extract(str(img)).total
        except ExtractionError as e:
            print(f"{img.name}: MISS (extraction failed: {e})")
            continue

        ok = num_match(predicted, actual)
        correct += ok
        print(f"{img.name}: {'OK  ' if ok else 'MISS'} predicted={predicted} actual={actual}")

    print(f"\nTotal-field accuracy: {correct}/{scored}")
