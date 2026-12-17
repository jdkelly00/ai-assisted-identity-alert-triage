"""Compare ticket dispositions and evidence IDs with the evaluation answer key."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_tickets(path):
    tickets = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(tickets, list) or not tickets:
        raise ValueError(f"{path.name}: expected a nonempty JSON array")
    by_id = {}
    for ticket in tickets:
        if not isinstance(ticket, dict):
            raise ValueError(f"{path.name}: every ticket must be a JSON object")
        case_id = ticket.get("case_id")
        citations = ticket.get("evidence_ids")
        if (
            not isinstance(case_id, str) or not case_id.strip()
            or not isinstance(ticket.get("disposition"), str)
            or not isinstance(citations, list)
            or any(not isinstance(citation, str) or not citation.strip() for citation in citations)
        ):
            raise ValueError(f"{path.name}: expected case_id, disposition, and evidence_ids")
        if case_id in by_id:
            raise ValueError(f"{path.name}: duplicate case ID {case_id}")
        by_id[case_id] = ticket
    return by_id


def compare(expected, submitted):
    results = []
    for case_id, key in expected.items():
        ticket = submitted.get(case_id, {})
        expected_ids = set(key["evidence_ids"])
        submitted_ids = set(ticket.get("evidence_ids", []))
        results.append({
            "case_id": case_id,
            "disposition_correct": ticket.get("disposition") == key["disposition"],
            "evidence_exact": submitted_ids == expected_ids,
            "missing_ids": sorted(expected_ids - submitted_ids),
            "unexpected_ids": sorted(submitted_ids - expected_ids),
            "ticket_present": case_id in submitted,
        })
    return results, sorted(submitted.keys() - expected.keys())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, default=ROOT / "data/evaluation/expected.json")
    parser.add_argument("--baseline", type=Path, default=ROOT / "output/evaluation/baseline.json")
    parser.add_argument("--drafts", type=Path, default=ROOT / "examples/ai_drafts.json")
    args = parser.parse_args()

    try:
        expected = load_tickets(args.expected)
        for label, path in (("Rules baseline", args.baseline), ("AI draft", args.drafts)):
            results, extra_cases = compare(expected, load_tickets(path))
            dispositions = sum(result["disposition_correct"] for result in results)
            evidence = sum(result["evidence_exact"] for result in results)
            print(f"{label}: disposition {dispositions}/{len(results)}, evidence IDs {evidence}/{len(results)}")
            for result in results:
                if not (result["disposition_correct"] and result["evidence_exact"]):
                    print(
                        f"  {result['case_id']}: present={result['ticket_present']}, "
                        f"disposition_correct={result['disposition_correct']}, "
                        f"missing IDs={result['missing_ids']}, extra IDs={result['unexpected_ids']}"
                    )
            if extra_cases:
                print(f"  Unexpected case IDs: {', '.join(extra_cases)}")
    except (OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    main()
