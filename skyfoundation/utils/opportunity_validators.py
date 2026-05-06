"""
Opportunity validation utilities.
"""

from .validators import ValidationError


VALID_CATEGORIES = {
    "technology",
    "business",
    "design",
    "marketing",
    "finance",
    "healthcare",
    "education",
}


def validate_opportunity(data: dict) -> dict:
    errors = {}

    name = (data.get("name") or "").strip()
    duration = (data.get("duration") or "").strip()
    start_date = (data.get("start_date") or "").strip()
    description = (data.get("description") or "").strip()
    skills = data.get("skills", [])
    category = (data.get("category") or "").strip().lower()
    future_opportunities = (
        data.get("future_opportunities") or ""
    ).strip()

    max_applicants = data.get("max_applicants")

    # Required fields
    if not name:
        errors["name"] = "Opportunity name is required."

    if not duration:
        errors["duration"] = "Duration is required."

    if not start_date:
        errors["start_date"] = "Start date is required."

    if not description:
        errors["description"] = "Description is required."

    if not skills:
        errors["skills"] = "At least one skill is required."

    if not category:
        errors["category"] = "Category is required."
    elif category not in VALID_CATEGORIES:
        errors["category"] = "Invalid category selected."

    if not future_opportunities:
        errors["future_opportunities"] = (
            "Future opportunities field is required."
        )

    # Optional max applicants
    if max_applicants not in (None, ""):
        try:
            max_applicants = int(max_applicants)
            if max_applicants <= 0:
                errors["max_applicants"] = (
                    "Max applicants must be greater than 0."
                )
        except ValueError:
            errors["max_applicants"] = (
                "Max applicants must be a number."
            )

    if errors:
        raise ValidationError(errors=errors)

    return {
        "name": name,
        "duration": duration,
        "start_date": start_date,
        "description": description,
        "skills": skills,
        "category": category,
        "future_opportunities": future_opportunities,
        "max_applicants": max_applicants,
    }