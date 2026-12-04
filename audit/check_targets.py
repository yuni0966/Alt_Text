"""Verify released aggregates and replay authored synthetic fixtures with Python 3.10+."""
from pathlib import Path
from statistics import median
import csv
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_audit():
    audit = load("analysis/review_counts.json")
    check(sum(audit["review_dispositions"].values()) == audit["issue_records"] == 225,
          "Inconsistent issue-record denominator")
    check((audit["archived_descriptions"], audit["archive_images"], audit["model_labels"],
           audit["reviewed_descriptions"], audit["descriptions_with_issue_records"]) ==
          (649, 50, 13, 640, 142), "Historical cohort changed")
    with (ROOT / "analysis/candidate_length_summary.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    summary = {r['target_scope']: (int(r['same_record_count']), float(r['median_words'])) for r in rows}
    check(summary == {"whole_reply": (436,51.), "first": (436,32.5), "recommended_or_first": (436,33.)},
          "Candidate-target summary changed")
    print("Source audit: 649 descriptions, 50 images, 13 model labels; 225 issue records across 142 of 640 reviewed descriptions.")
    print("Matched subset: 436 descriptions; median words 51 / 32.5 / 33 across three target choices (archived summaries).")


def selected_text(entry):
    text = entry["raw_response"]
    mode = entry["selection_mode"]
    if mode == "anchored":
        return text[slice(*entry["span"])]
    if mode == "first_paragraph":
        return text.split("\n\n")[0]
    if mode == "whole_response":
        return text
    if mode == "unresolved":
        return None
    if mode == "zero_imputation":
        return ""
    raise ValueError("Unknown selection rule: " + mode)


def word_count(text):
    if text is None:
        return None
    return len(re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?|[0-9]+(?:[.][0-9]+)?", text))


def verify_constructed_cases():
    panels = load("analysis/constructed_target_cases.json")
    archive = load("analysis/constructed_expected.json")
    expected = {row["id"]: row for row in archive["results"]}
    checked = set()
    for group in panels["groups"]:
        for entry in group["conditions"]:
            label = group["id"] + "_" + entry["id"]
            target = selected_text(entry)
            source = entry["raw_response"]
            facts = None if target is None else [
                k for k, token in group["facts"].items() if token.lower() in target.lower()]
            selected_hash = None if target is None else hashlib.sha256(target.encode()).hexdigest()
            check(label not in checked and target == entry["selected_text"], label)
            check(word_count(source) == expected[label]["raw_words"] and
                  word_count(target) == expected[label]["selected_words"] and
                  selected_hash == expected[label]["selected_sha256"] and
                  facts == entry["expected_selected_facts"] == expected[label]["selected_facts"], label)
            checked.add(label)
    check(checked == set(expected) and len(checked)==16 and len(panels["groups"])==8, "Fixture coverage")
    valid = [value for value in panels["missingness_probe"]["values"] if value is not None]
    filled = [value if value is not None else 0 for value in panels["missingness_probe"]["values"]]
    check((median(valid), median(filled)) ==
          (archive["missingness"]["valid_median"], archive["missingness"]["zero_filled_median"]), "Missingness probe")
    print("Constructed target-extraction check: 16 conditions in 8 authored pairs match archived selections, counts and facts.")


if __name__ == '__main__':
    verify_audit()
    verify_constructed_cases()
