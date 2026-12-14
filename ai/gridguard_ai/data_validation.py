"""Mapping boundary for future authorised source files; no official schema is assumed."""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class InputMapping:
    candidate_id: str
    notification_id: str
    notification_candidate_id: str
    notification_started_at: str
    notification_category: str
    notification_work_note: str | None = None


def validate_mapping(candidate_rows: list[dict], notification_rows: list[dict], mapping: InputMapping) -> dict:
    required_candidate = {mapping.candidate_id}
    required_notification = {mapping.notification_id, mapping.notification_candidate_id, mapping.notification_started_at, mapping.notification_category}
    if mapping.notification_work_note:
        required_notification.add(mapping.notification_work_note)
    for name, rows, required in (("candidate", candidate_rows, required_candidate), ("notification", notification_rows, required_notification)):
        for index, row in enumerate(rows):
            missing = required - row.keys()
            if missing:
                raise ValueError(f"{name} row {index} missing columns: {sorted(missing)}")
    ids = [str(row[mapping.candidate_id]).strip() for row in candidate_rows]
    if any(not x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError("Candidate IDs must be nonempty and unique")
    notification_ids = [str(row[mapping.notification_id]).strip() for row in notification_rows]
    if any(not x for x in notification_ids) or len(notification_ids) != len(set(notification_ids)):
        raise ValueError("Notification IDs must be nonempty and unique")
    unknown = {str(row[mapping.notification_candidate_id]).strip() for row in notification_rows} - set(ids)
    if unknown:
        raise ValueError(f"Notification candidate IDs lack verified candidate mapping: {sorted(unknown)[:5]}")
    for row in notification_rows:
        value = row[mapping.notification_started_at]
        try:
            datetime.fromisoformat(value) if isinstance(value, str) else value.date()
        except (ValueError, AttributeError, TypeError):
            raise ValueError("Invalid notification date") from None
    return {"candidates": len(ids), "notifications": len(notification_ids)}
