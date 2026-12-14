"""Canonical row construction after an explicit source mapping is validated."""
from datetime import datetime
from .data_validation import InputMapping, validate_mapping


def canonicalize(candidate_rows: list[dict], notification_rows: list[dict], mapping: InputMapping) -> list[dict]:
    validate_mapping(candidate_rows, notification_rows, mapping)
    records = {str(row[mapping.candidate_id]).strip(): {"external_id": str(row[mapping.candidate_id]).strip(), "events": []} for row in candidate_rows}
    for row in notification_rows:
        date = row[mapping.notification_started_at]
        if isinstance(date, str):
            date = datetime.fromisoformat(date)
        records[str(row[mapping.notification_candidate_id]).strip()]["events"].append({"external_id": str(row[mapping.notification_id]).strip(), "started_at": date, "category": str(row[mapping.notification_category]), "work_note": str(row[mapping.notification_work_note]) if mapping.notification_work_note and row[mapping.notification_work_note] is not None else None})
    for record in records.values():
        record["events"].sort(key=lambda event: event["started_at"])
    return list(records.values())
