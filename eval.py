import argparse
import json
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from extract import ExtractionError, extract
from schema import clean_no

TOLERANCE = 0.02


def gt_total(gt_path: Path) -> float | None:
    rec = json.loads(gt_path.read_text())
    return clean_no(rec.get("total", {}).get("total_price"))


def num_match(a: float | None, b: float | None, tol: float = TOLERANCE) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= tol * max(abs(a), abs(b))


def run_eval(folder: Path) -> dict:
    correct = 0
    rows = []

    for img in sorted(folder.glob("*.png")):
        gt_file = img.with_name(f"{img.stem}.gt.json")
        if not gt_file.exists():
            print(f"{img.name}: skipped (no ground truth)")
            continue

        actual = gt_total(gt_file)
        if actual is None:
            print(f"{img.name}: skipped (ground truth has no total)")
            continue

        error = None
        t0 = time.perf_counter()
        try:
            predicted = extract(str(img)).total
        except ExtractionError as e:
            predicted, error = None, str(e)
        elapsed = time.perf_counter() - t0

        ok = num_match(predicted, actual)
        correct += ok
        rows.append(
            {
                "image": img.name,
                "ok": ok,
                "predicted": predicted,
                "actual": actual,
                "seconds": round(elapsed, 2),
                "error": error,
            }
        )
        status = "OK  " if ok else "MISS"
        detail = f"(extraction failed: {error})" if error else f"predicted={predicted} actual={actual}"
        print(f"{img.name}: {status} {detail} [{elapsed:.1f}s]")

    scored = len(rows)
    times = [r["seconds"] for r in rows]
    return {
        "model": os.getenv("OLLAMA_VLM_MODEL", "qwen2.5vl:7b"),
        "host": os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
        "folder": str(folder),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tolerance": TOLERANCE,
        "correct": correct,
        "scored": scored,
        "accuracy": round(correct / scored, 4) if scored else None,
        "latency_s": {
            "mean": round(statistics.mean(times), 2),
            "median": round(statistics.median(times), 2),
            "min": round(min(times), 2),
            "max": round(max(times), 2),
        }
        if times
        else None,
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score total-field accuracy on exported CORD samples")
    parser.add_argument("-f", "--folder", default="samples/cord", help="folder of *.png + *.gt.json pairs")
    parser.add_argument("-m", "--model", help="override OLLAMA_VLM_MODEL for this run")
    parser.add_argument("-o", "--out", default="results.json", help="where to write the results artifact")
    args = parser.parse_args()

    if args.model:
        os.environ["OLLAMA_VLM_MODEL"] = args.model

    results = run_eval(Path(args.folder))

    out = Path(args.out)
    out.write_text(json.dumps(results, indent=2))

    print(f"\nModel: {results['model']}")
    print(f"Total-field accuracy: {results['correct']}/{results['scored']}")
    if results["latency_s"]:
        print(f"Latency per receipt: median {results['latency_s']['median']}s, mean {results['latency_s']['mean']}s")
    print(f"Results written to {out}")
