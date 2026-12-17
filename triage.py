"""Correlate a synthetic sign-in with its offboarding and access records."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPLICATION_EVIDENCE = "Application activity logs would be needed to verify resource use."


def read_records(path, required_columns, id_column):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not set(required_columns).issubset(reader.fieldnames or []):
            raise ValueError(f"{path.name}: expected columns {', '.join(required_columns)}")
        records = []
        seen_ids = set()
        for line, row in enumerate(reader, start=2):
            if None in row or any(row[column] is None for column in required_columns):
                raise ValueError(f"{path.name}:{line}: malformed row")
            record = {column: row[column].strip() for column in required_columns}
            record_id = record[id_column]
            if not record_id or not record["account_id"] or record_id in seen_ids:
                raise ValueError(f"{path.name}:{line}: blank or duplicate record ID, or blank account ID")
            seen_ids.add(record_id)
            records.append(record)
    return records


def utc_timestamp(value, record_id):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("missing timezone")
        return parsed.astimezone(timezone.utc)
    except ValueError as error:
        raise ValueError(f"{record_id}: expected an ISO 8601 timestamp with timezone") from error


def normalize_timestamp(record, id_column):
    record["timestamp"] = utc_timestamp(record["timestamp"], record[id_column]).isoformat()


def load_cases(data_dir):
    sign_ins = read_records(
        data_dir / "sign_ins.csv", ("event_id", "account_id", "timestamp", "result"), "event_id"
    )
    offboarding = read_records(
        data_dir / "offboarding.csv", ("record_id", "account_id", "timestamp"), "record_id"
    )
    access = read_records(
        data_dir / "account_access.csv",
        ("record_id", "account_id", "timestamp", "enabled", "access_group"),
        "record_id",
    )
    if not sign_ins:
        raise ValueError("sign_ins.csv: at least one sign-in event is required")

    cutoff_by_account = {}
    for record in offboarding:
        normalize_timestamp(record, "record_id")
        account = record["account_id"]
        if account in cutoff_by_account:
            raise ValueError(f"offboarding.csv: multiple cutoffs for {account}")
        cutoff_by_account[account] = record

    snapshots_by_account = defaultdict(list)
    snapshot_times = set()
    for record in access:
        normalize_timestamp(record, "record_id")
        if record["enabled"] not in {"true", "false"}:
            raise ValueError(f"{record['record_id']}: enabled must be true or false")
        key = (record["account_id"], record["timestamp"])
        if key in snapshot_times:
            raise ValueError(f"{record['record_id']}: multiple access snapshots at the same time")
        snapshot_times.add(key)
        snapshots_by_account[record["account_id"]].append(record)

    cases = []
    for event in sign_ins:
        normalize_timestamp(event, "event_id")
        if event["result"] not in {"success", "failure"}:
            raise ValueError(f"{event['event_id']}: result must be success or failure")
        account = event["account_id"]
        cutoff = cutoff_by_account.get(account)
        snapshot = max(
            (
                record for record in snapshots_by_account[account]
                if record["timestamp"] <= event["timestamp"]
            ),
            key=lambda record: record["timestamp"],
            default=None,
        )
        timeline = [{"type": "sign_in", **event}]
        if cutoff:
            timeline.append({"type": "offboarding_cutoff", **cutoff})
        if snapshot:
            timeline.append({"type": "access_snapshot", **snapshot})
        cases.append({
            "case_id": event["event_id"],
            "sign_in": event,
            "offboarding_cutoff": cutoff,
            "access_snapshot": snapshot,
            "timeline": sorted(timeline, key=lambda record: record["timestamp"]),
        })
    return cases


def decide(event, cutoff):
    if cutoff is None:
        return "review", "Confirm the expected access cutoff with the account owner."
    if event["timestamp"] < cutoff["timestamp"]:
        return "close", "Close this offboarding alert. The sign-in preceded the scheduled cutoff."
    if event["result"] == "success":
        return "escalate", "Escalate to the identity team and verify offboarding and application activity."
    return "review", "Review the failed attempt and verify that offboarding completed."


def baseline_ticket(case):
    event, cutoff, snapshot = (
        case["sign_in"], case["offboarding_cutoff"], case["access_snapshot"]
    )
    disposition, next_step = decide(event, cutoff)
    facts = [f"Sign-in {event['event_id']} at {event['timestamp']} recorded {event['result']}."]
    open_questions = []
    if cutoff:
        facts.append(f"Scheduled cutoff {cutoff['record_id']} was {cutoff['timestamp']}.")
    else:
        open_questions.append("What was the scheduled offboarding cutoff?")
    if snapshot:
        group = snapshot["access_group"]
        status = "enabled" if snapshot["enabled"] == "true" else "disabled"
        facts.append(
            f"Snapshot {snapshot['record_id']} at {snapshot['timestamp']} "
            f"showed the account {status} and its group assignment as {group or 'unlisted'}."
        )
    else:
        open_questions.append("Can an access snapshot from at or before the sign-in be obtained?")
    if disposition == "escalate":
        open_questions.append(APPLICATION_EVIDENCE)
        if snapshot and snapshot["enabled"] == "false":
            open_questions.append("Did account status change between the snapshot and sign-in?")
    return {
        "case_id": case["case_id"],
        "disposition": disposition,
        "summary": " ".join(facts),
        "evidence_ids": [record.get("event_id") or record["record_id"] for record in case["timeline"]],
        "open_questions": open_questions,
        "next_step": next_step,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data/development")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "output/development")
    args = parser.parse_args()

    try:
        cases = load_cases(args.data_dir)
        tickets = [baseline_ticket(case) for case in cases]
        prompt = (ROOT / "ai_prompt.md").read_text(encoding="utf-8")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        evidence = json.dumps(cases, indent=2)
        (args.output_dir / "evidence.json").write_text(evidence + "\n", encoding="utf-8")
        (args.output_dir / "baseline.json").write_text(
            json.dumps(tickets, indent=2) + "\n", encoding="utf-8"
        )
        (args.output_dir / "ai_input.md").write_text(
            prompt.rstrip() + "\n\nEvidence records\n\n```json\n" + evidence + "\n```\n",
            encoding="utf-8",
        )
    except (OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    print(f"Wrote {len(cases)} evidence records and baseline tickets to {args.output_dir}")


if __name__ == "__main__":
    main()
