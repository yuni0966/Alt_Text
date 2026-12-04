"""Exercise the original R7 pre-reread decision on a new illustrative fixture."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "source"))
import cheap7


def forbidden_read():
    raise AssertionError("A closed inventory with no requested group requested a second read")


def main():
    case = json.loads((ROOT / "fixtures/closed_inventory.json").read_text(encoding="utf-8"))
    matrix, claim = case["first_read"], case["claim"]
    result = cheap7.decide(matrix, forbidden_read, claim)
    if result != ("U", "no_first_read_anchor"):
        raise AssertionError(result)
    print("PASS | missing group in a closed inventory -> REVIEW; zero second reads.")
    # A visible target and an unreadable group label both require the ordinary decision path.
    for token in ("north", ""):
        varied = [row.copy() for row in matrix]
        varied[1][1] = token
        if cheap7.absent(varied, claim):
            raise AssertionError("The guard fired even though a competing interpretation remains")
    print("PASS | visible target or unreadable group -> guard defers to the original verifier.")


if __name__ == "__main__":
    main()
