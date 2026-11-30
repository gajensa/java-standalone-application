"""Run the sample cases and report accuracy against expected actions."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from agent import Ticket, handle, ollama_describer, rule_based_describer

CASES_PATH = Path(__file__).parent / "cases.json"
MIN_ACCURACY = 0.9


def main() -> int:
    describer = ollama_describer if "--ollama" in sys.argv[1:] else rule_based_describer
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    passed = 0
    for case in cases:
        ticket = Ticket(id=case["id"], text=case["text"])
        decision = handle(ticket, describer=describer)
        ok = decision.action == case["expected_action"]
        passed += ok
        status = "PASS" if ok else "FAIL"
        print(f"{status}\t{ticket.id}\texpected={case['expected_action']}\tgot={decision.action}")

    accuracy = passed / len(cases)
    print(f"\naccuracy: {passed}/{len(cases)} = {accuracy:.0%}")
    return 0 if accuracy >= MIN_ACCURACY else 1


if __name__ == "__main__":
    sys.exit(main())
