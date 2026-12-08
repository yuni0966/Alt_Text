"""Replay public tests. Optionally compare an authorized local statistical export."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
import re
from statistics import median, quantiles

HERE = Path(__file__).resolve().parent
DATA = HERE / "analysis"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(rows):
    """Output aggregates only. Do not treat unresolved spans as zero-length answers."""
    keys = [(r["image_analysis_id"], r["model"]) for r in rows]
    require(len(keys) == len(set(keys)), "Duplicate image/model cell")
    images = Counter(i for i, _ in keys)
    models = len({m for _, m in keys})
    groups = Counter()
    triples = []
    for r in rows:
        a, b = r["first"]["words"], r["recommended_or_first"]["words"]
        if r["candidate_statistics_excluded_by_review"]:
            groups["excluded_by_review"] += 1
        elif a is None or b is None:
            groups["neither" if a is b is None else "first_only" if b is None else "preferred_only"] += 1
        else:
            t = (r["whole_reply_words"], a, b)
            require(all(type(n) is int and n >= 0 for n in t), "Invalid word count")
            groups["matched"] += 1
            triples.append(t)
    require(len(triples) >= 2, "Insufficient matched rows")
    lengths = {}
    for key, series in zip(("whole_reply", "first", "recommended_or_first"), zip(*triples)):
        q1, _, q3 = quantiles(series, n=4, method="inclusive")
        lengths[key] = dict(q1=q1, median=median(series), q3=q3)
    diff = [full - first for full, first, _ in triples]
    return dict(records=len(rows), images=len(images), model_labels=models,
                complete_images=sum(n == models for n in images.values()),
                extraction=dict(Counter(r["extraction_status"] for r in rows)),
                mutually_exclusive_cohorts=dict(groups), word_counts=lengths,
                paired_whole_minus_first=dict(median=median(diff),
                    positive=sum(x > 0 for x in diff), zero=diff.count(0),
                    negative=sum(x < 0 for x in diff)))


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def f1(a, b, n):
    def grams(text):
        t = tokens(text)
        return Counter(tuple(t[i:i+n]) for i in range(len(t)-n+1))
    u, v = grams(a), grams(b)
    return Fraction(2 * sum((u & v).values()), sum(u.values()) + sum(v.values()))


def replay(cases):
    """Use exact fractions so a floating-point tie cannot change a ranking."""
    triples, cards = [], []
    for row in cases["binding"]:
        a, b, c = (row[k] for k in ("A", "B", "C"))
        require(Counter(tokens(a)) == Counter(tokens(b)), "Broken token swap")
        scores = {"id": row["id"]}
        for n in (1, 2):
            wrong, right = f1(a, b, n), f1(a, c, n)
            scores[f"n{n}"] = dict(swapped=str(wrong), faithful=str(right),
                                    higher="tie" if wrong == right else "swapped" if wrong > right else "faithful")
        triples.append(scores)
    for row in cases["evidence"]:
        claim, observation = Counter(tokens(row["claim"])), Counter(tokens(row["evidence"]))
        ratio = Fraction(sum((claim & observation).values()), sum(claim.values()))
        prediction = "supported" if ratio == 1 else "unresolved"
        cards.append(dict(id=row["id"], coverage=str(ratio), prediction=prediction,
                          expected=row["expected_state"]))
    hedges = set(cases["hedge_words"])
    scope = [dict(id=r["id"], prediction=bool(set(tokens(r["text"])) & hedges),
                  expected=r["expected_target_qualified"]) for r in cases["scope"]]
    return dict(binding=triples, evidence=cards, scope=scope)


def check():
    data = read(DATA / "cohort.json")
    g = data["mutually_exclusive_cohorts"]
    require(sum(g.values()) == sum(data["extraction"].values()) == data["records"], "Cohort mismatch")
    pairs = data["paired_whole_minus_first"]
    require(sum(pairs[k] for k in ("positive", "zero", "negative")) == g["matched"], "Pair count mismatch")
    with (DATA / "candidate_length_summary.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 3 and all(int(r["same_record_count"]) == g["matched"] and
            float(r["median_words"]) == data["word_counts"][r["target_scope"]]["median"] for r in rows),
            "Length summaries disagree")
    h = read(DATA / "score_history.json")
    bins = h["score_rows_per_unit"]
    require(sum(bins.values()) == h["units"] and
            sum(int(k)*v for k, v in bins.items()) == h["score_rows"] ==
            h["unit_framework_pairs"] + h["extra_same_framework_history_rows"], "Score lineage mismatch")
    print(f"Aggregate checks: {g['matched']}/{data['records']} matched responses. "
          f"{h['score_rows']} score rows represent {h['units']} units.")
    actual = replay(read(DATA / "synthetic_probes.json"))
    require(actual == read(DATA / "expected_probes.json"), "A per-case replay differs from the archive")
    print("Bigram F1 ranks (higher score):", dict(Counter(r["n2"]["higher"] for r in actual["binding"])))
    for k in ("evidence", "scope"):
        rows = actual[k]
        print(f"{k} rule agreement: {sum(r['prediction']==r['expected'] for r in rows)}/{len(rows)}")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, help="Local authorized 649-record derived JSON. No network access.")
    args = p.parse_args()
    expected = check()
    if args.records:
        require(summarize(read(args.records)["records"]) == expected, "Derived cohort mismatch")
        print("Recomputed all released cohort statistics from the supplied local export.")
    else:
        print("No private export supplied. Only aggregate identities and synthetic cases were checked.")
