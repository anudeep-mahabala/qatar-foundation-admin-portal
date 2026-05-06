"""
Opportunity service.
All business logic for creating, reading, updating, and deleting opportunities.
No Flask request/response objects — pure Python only.
"""
import logging
from ..extensions import db
from ..models.opportunity import Opportunity

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ #
#  Custom exceptions                                                   #
# ------------------------------------------------------------------ #

class OpportunityNotFoundError(Exception):
    """Raised when an opportunity does not exist or does not belong to the admin."""


# ------------------------------------------------------------------ #
#  CRUD operations                                                     #
# ------------------------------------------------------------------ #

def get_all_opportunities(admin_id: int) -> list[Opportunity]:
    """Return all opportunities owned by this admin, newest first."""
    return (
        Opportunity.query
        .filter_by(admin_id=admin_id)
        .order_by(Opportunity.created_at.desc())
        .all()
    )


def get_opportunity(opportunity_id: int, admin_id: int) -> Opportunity:
    """
    Return a single opportunity that belongs to this admin.

    Raises:
        OpportunityNotFoundError: if not found or belongs to another admin.
    """
    opp = Opportunity.query.filter_by(id=opportunity_id, admin_id=admin_id).first()
    if not opp:
        raise OpportunityNotFoundError(
            f"Opportunity {opportunity_id} not found for this account."
        )
    return opp


def create_opportunity(admin_id: int, data: dict) -> Opportunity:
    """Create and persist a new opportunity."""
    skills_raw = data.get("skills", [])
    skills_str = ", ".join(skills_raw) if isinstance(skills_raw, list) else skills_raw

    opp = Opportunity(
        admin_id=admin_id,
        name=data["name"].strip(),
        duration=data["duration"].strip(),
        start_date=data["start_date"],
        description=data["description"].strip(),
        skills=skills_str,
        category=data["category"],
        future_opportunities=data["future_opportunities"].strip(),
        max_applicants=data.get("max_applicants") or None,
    )
    db.session.add(opp)
    db.session.commit()
    logger.info("Opportunity created: id=%s name=%r admin_id=%s", opp.id, opp.name, admin_id)
    return opp


def update_opportunity(opportunity_id: int, admin_id: int, data: dict) -> Opportunity:
    """
    Update an existing opportunity that belongs to this admin.

    Raises:
        OpportunityNotFoundError: if not found or owned by another admin.
    """
    opp = get_opportunity(opportunity_id, admin_id)

    skills_raw = data.get("skills", opp.skills)
    skills_str = ", ".join(skills_raw) if isinstance(skills_raw, list) else skills_raw

    opp.name = data.get("name", opp.name).strip()
    opp.duration = data.get("duration", opp.duration).strip()
    opp.start_date = data.get("start_date", opp.start_date)
    opp.description = data.get("description", opp.description).strip()
    opp.skills = skills_str
    opp.category = data.get("category", opp.category)
    opp.future_opportunities = data.get("future_opportunities", opp.future_opportunities).strip()
    opp.max_applicants = data.get("max_applicants") or None

    db.session.commit()
    logger.info("Opportunity updated: id=%s admin_id=%s", opp.id, admin_id)
    return opp


def delete_opportunity(opportunity_id: int, admin_id: int) -> None:
    """
    Permanently delete an opportunity that belongs to this admin.

    Raises:
        OpportunityNotFoundError: if not found or owned by another admin.
    """
    opp = get_opportunity(opportunity_id, admin_id)
    db.session.delete(opp)
    db.session.commit()
    logger.info("Opportunity deleted: id=%s admin_id=%s", opportunity_id, admin_id)