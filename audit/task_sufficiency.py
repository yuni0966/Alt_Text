"""M02. Does every interpretation compatible with accessible evidence give the same answer?"""
from itertools import product
import json
from pathlib import Path


def answer(world, question):
    fields = question["fields"]
    op = question["op"]
    if op == "lookup":
        return [world[k] for k in fields]
    if op == "keys":
        # The description explicitly names the destinations. Only times vary.
        return fields
    if op == "argmax":
        best = max(world[k] for k in fields)
        return [k for k in fields if world[k] == best]
    if op == "ascending":
        return all(world[a] < world[b] for a, b in zip(fields, fields[1:]))
    if op == "dry_days":
        return [k.removesuffix("_weather") for k in fields if world[k] == "sunny"]
    raise ValueError(op)


def satisfies(world, rule):
    if rule["op"] == "eq":
        return world[rule["field"]] == rule["value"]
    if rule["op"] == "argmax":
        return answer(world, rule) == [rule["value"]]
    if rule["op"] == "ascending":
        return answer(world, rule)
    raise ValueError(rule)


def evaluate(group):
    domains = group["domains"]
    worlds = [dict(zip(domains, values)) for values in product(*domains.values())]
    compatible = [w for w in worlds if all(satisfies(w, r) for r in group["description_constraints"])]
    for condition in group["conditions"]:
        visible = condition["present"] and condition["accessible"]
        facts = group["supplement"]["facts"] if visible else {}
        remaining = [w for w in compatible if all(w[k] == v for k, v in facts.items())]
        if not remaining:
            raise ValueError("Inconsistent fixture")
        for task in group["tasks"]:
            answers = []
            for w in remaining:
                value = answer(w, task)
                if value not in answers:
                    answers.append(value)
            yield dict(id="_".join((group["id"], task["id"], condition["id"])),
                       compatible_world_count=len(remaining), possible_answers=answers,
                       computed_sufficient=len(answers) == 1)


def main():
    data = Path(__file__).resolve().parent / "analysis"
    cases = json.loads((data / "task_cases.json").read_text(encoding="utf-8"))
    expected = json.loads((data / "task_expected.json").read_text(encoding="utf-8"))
    rows = [r for g in cases for r in evaluate(g)]
    if rows != expected or len(rows) != 24:
        raise ValueError("Task replay differs from archived results")
    scores = {r["id"]: r["computed_sufficient"] for r in rows}
    tasks = sum(scores[f"{g['id']}_T1_{c}"] != scores[f"{g['id']}_T2_{c}"]
                for g in cases for c in ("C0", "C1"))
    supplements = sum(scores[f"{g['id']}_{t}_C0"] != scores[f"{g['id']}_{t}_C1"]
                      for g in cases for t in ("T1", "T2"))
    print(f"Sufficient in {sum(scores.values())}/{len(rows)} constructed conditions. "
          f"Task switches changed {tasks}/12 decisions. Supplement switches changed {supplements}/12.")


if __name__ == "__main__":
    main()
