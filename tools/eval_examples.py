"""Run the sample pages through one or more models and print a results table.

Usage:  python tools/eval_examples.py muse-ember-1.1 muse-spark-1.3
Needs MODEL_API_KEY (or GEMINI_API_KEY) in .env.
"""

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from PIL import Image

load_dotenv(ROOT / ".env")
import redpen_core as rp  # noqa: E402

# Ground truth for the bundled sample pages: (first wrong line, error type)
TRUTH = {
    "01-distribution.jpg": (1, "distribution"),
    "02-sign-error.jpg": (1, "sign_error"),
    "03-quadratic.jpg": (3, "sign_error"),
    "04-all-correct.jpg": (-1, None),
    "05-fraction.jpg": (3, "unbalanced_equation"),
    "06-exponent.jpg": (1, "exponent_rule"),
    "07-arithmetic.jpg": (2, "arithmetic"),
    "08-quadratic-correct.jpg": (-1, None),
}


def main(models):
    print("| Model | Page | Expected line | Found line | Line right | Type (expected → found) | Time (s) |")
    print("|---|---|---|---|---|---|---|")
    for model in models:
        os.environ["REDPEN_MODELS"] = model
        lines_ok, types_ok, times = 0, 0, []
        for name, (line, kind) in TRUTH.items():
            t = time.time()
            r, _ = rp.analyze(Image.open(ROOT / "examples" / name))
            dt = time.time() - t
            times.append(dt)
            ok = r["error_line"] == line
            lines_ok += ok
            types_ok += kind is None or r["error_type"] == kind
            fmt = lambda i: str(i + 1) if i >= 0 else "none"
            print(f"| {model} | {name} | {fmt(line)} | {fmt(r['error_line'])} | {'✅' if ok else '❌'} | "
                  f"{kind or '-'} → {r['error_type'] if r['has_error'] else '-'} | {dt:.1f} |")
        n = len(TRUTH)
        print(f"\n{model}: first wrong line {lines_ok}/{n}, error type {types_ok}/{n}, "
              f"mean {sum(times) / n:.1f}s\n", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:] or ["muse-ember-1.1"])
