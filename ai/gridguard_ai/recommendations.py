"""Transparent suggested checks; approval remains in the backend workflow."""


def recommendation_for(evidence: list, completeness: dict, band: str):
    if any("breakdown" in str(item).lower() for item in evidence):
        return "Review prior breakdown records and inspect the asset", "A prior breakdown appears in the available maintenance history."
    if any("corrective" in str(item).lower() for item in evidence):
        return "Review corrective maintenance and inspect outstanding issues", "Corrective activity appears in the available maintenance history."
    if not completeness.get("has_history"):
        return "Verify asset history and consider a field inspection", "Maintenance history is unavailable; missing data is not evidence of low risk."
    if band == "High":
        return "Review maintenance history and schedule an engineer assessment", "This asset ranks in the high priority group for this model run."
    return "Review during the next maintenance planning cycle", "This recommendation follows the current ranking and available evidence."
