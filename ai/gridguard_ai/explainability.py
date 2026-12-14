"""Evidence text derives only from recorded pre-cutoff features."""


def evidence_for(features: dict) -> list[str]:
    items = []
    for key, label in (("breakdown_count", "Prior breakdown notifications"), ("corrective_count", "Prior corrective notifications"), ("preventive_count", "Prior preventive notifications"), ("recent_count", "Notifications in previous 90 days")):
        if features[key]:
            items.append(f"{label}: {int(features[key])}")
    if not features["has_history"]:
        items.append("No maintenance notifications available before scoring cutoff")
    return items
