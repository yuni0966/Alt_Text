"""Recalculate paired differences from archived aggregates. No new model inference."""
import json
from pathlib import Path

data = json.loads(Path(__file__).with_name("paired_counts.json").read_text(encoding="utf8"))
assert set(data) == {"330101", "330102", "330103"}
for seed, panels in sorted(data.items()):
    a, b = (panels["batch"][m] for m in ("base", "cheap7"))
    assert all(a[k] == b[k] for k in ("eligible", "unsafe", "needs_review", "n"))
    assert b["correct"] - a["correct"] == b["gain"] - b["loss"] == 89
    print(seed, "same archived inputs")
    for field, den in (("correct", "eligible"), ("danger", "unsafe"), ("u_auto", "needs_review")):
        print(f"  {field}: {a[field]}/{a[den]} -> {b[field]}/{b[den]}")
    print(f"  correct coverage change: {100*(b['correct']-a['correct'])/a['eligible']:+.2f} pp")
    x, y = (panels["sparse"][m] for m in ("base", "cheap7"))
    assert x["images"] == y["images"] == 320
    print(f"  second reads per 320 single-query images: {x['second_images']} -> {y['second_images']}")
print("Seeds share the same examples. Do not pool their denominators.")

