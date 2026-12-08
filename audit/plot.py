"""Write the public figure from the released aggregate file, using only Python."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
s = json.loads((here / "analysis/cohort.json").read_text(encoding="utf-8"))
n = s["mutually_exclusive_cohorts"]["matched"]
p = s["paired_whole_minus_first"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="418" viewBox="0 0 1000 418" role="img">',
       '<title>Word counts on the same responses under three extraction rules</title>',
       '<rect width="100%" height="100%" fill="#ffffff"/>',
       '<g font-family="Arial, Helvetica, sans-serif" fill="#192d45">']


def text(x, y, value, size=17, weight=400, align="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{align}">{value}</text>')


def pos(v):
    return 246 + 5.2 * v


text(32, 45, "How much text counts as the description?", 29, 700)
text(32, 80, f"Same {n} responses throughout. Dots show medians. Lines span the middle 50% of word counts.", 18)
text(805, 120, "Median  [Q1, Q3]", 17, 700)
for tick in range(0, 101, 20):
    x = pos(tick)
    svg.append(f'<path d="M{x} 126V291" stroke="#d4dfe8"/>')
    text(x, 314, tick, 16, align="middle")
text(506, 340, "Words", 16, align="middle")
for i, (k, label) in enumerate([("whole_reply","Entire response"), ("first","First description"),
                                ("recommended_or_first","Recommended or first")]):
    y = 154 + 54 * i
    a = s["word_counts"][k]
    lo, mid, hi = a["q1"], a["median"], a["q3"]
    color = "#264b80" if i == 0 else "#007466"
    text(32, y+6, label, 18)
    svg.extend([f'<path d="M{pos(lo)} {y}H{pos(hi)}" stroke="{color}" stroke-width="6"/>',
                f'<circle cx="{pos(mid)}" cy="{y}" r="9" fill="{color}" stroke="white" stroke-width="2"/>'])
    text(805, y+6, f"{mid:g}  [{lo:g}, {hi:g}]", 18)
text(32, 384, f"First description versus entire response   /   {p['positive']} shorter, {p['zero']} unchanged, {p['negative']} longer.", 19, 700)
svg.append("</g></svg>")
(here / "lengths.svg").write_text("\n".join(svg)+"\n", encoding="utf-8", newline="\n")
