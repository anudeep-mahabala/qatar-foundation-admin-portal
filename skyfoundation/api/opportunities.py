"""
Opportunities API Blueprint  —  /api/opportunities/*

Endpoints
---------
GET    /api/opportunities          List all opportunities for logged-in admin
POST   /api/opportunities          Create a new opportunity
GET    /api/opportunities/<id>     Get a single opportunity (must belong to admin)
PUT    /api/opportunities/<id>     Update an opportunity
DELETE /api/opportunities/<id>     Delete an opportunity
"""
import logging
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..services import (
    get_all_opportunities,
    get_opportunity,
    create_opportunity,
    update_opportunity,
    delete_opportunity,
    OpportunityNotFoundError,
)
from ..utils import validate_opportunity, ValidationError, success, error

logger = logging.getLogger(__name__)

opportunities_bp = Blueprint("opportunities", __name__, url_prefix="/api/opportunities")


def _admin_id() -> int:
    """Extract the integer admin ID from the current JWT."""
    return int(get_jwt_identity())


# ------------------------------------------------------------------ #
#  GET /api/opportunities                                              #
# ------------------------------------------------------------------ #

@opportunities_bp.get("")
@jwt_required()
def list_opportunities():
    """Return all opportunities created by the logged-in admin."""
    admin_id = _admin_id()
    opportunities = get_all_opportunities(admin_id)
    return success(
        data={"opportunities": [o.to_dict() for o in opportunities]},
        message=f"{len(opportunities)} opportunit{'y' if len(opportunities) == 1 else 'ies'} found.",
    )


# ------------------------------------------------------------------ #
#  POST /api/opportunities                                             #
# ------------------------------------------------------------------ #

@opportunities_bp.post("")
@jwt_required()
def create_opportunity_route():
    """Create a new opportunity linked to the logged-in admin."""
    admin_id = _admin_id()
    data = request.get_json(silent=True) or {}

    try:
        clean = validate_opportunity(data)
    except ValidationError as exc:
        return error("Validation failed.", errors=exc.errors, status=422)

    opp = create_opportunity(admin_id=admin_id, data=clean)
    return success(
        data={"opportunity": opp.to_dict()},
        message="Opportunity created successfully.",
        status=201,
    )


# ------------------------------------------------------------------ #
#  GET /api/opportunities/<id>                                         #
# ------------------------------------------------------------------ #

@opportunities_bp.get("/<int:opportunity_id>")
@jwt_required()
def get_opportunity_route(opportunity_id: int):
    """Return a single opportunity that belongs to the logged-in admin."""
    admin_id = _admin_id()
    try:
        opp = get_opportunity(opportunity_id, admin_id)
    except OpportunityNotFoundError as exc:
        return error(str(exc), status=404)

    return success(data={"opportunity": opp.to_dict()})


# ------------------------------------------------------------------ #
#  PUT /api/opportunities/<id>                                         #
# ------------------------------------------------------------------ #

@opportunities_bp.put("/<int:opportunity_id>")
@jwt_required()
def update_opportunity_route(opportunity_id: int):
    """Update an existing opportunity that belongs to the logged-in admin."""
    admin_id = _admin_id()
    data = request.get_json(silent=True) or {}

    try:
        clean = validate_opportunity(data)
    except ValidationError as exc:
        return error("Validation failed.", errors=exc.errors, status=422)

    try:
        opp = update_opportunity(opportunity_id, admin_id, clean)
    except OpportunityNotFoundError as exc:
        return error(str(exc), status=404)

    return success(
        data={"opportunity": opp.to_dict()},
        message="Opportunity updated successfully.",
    )


# ------------------------------------------------------------------ #
#  DELETE /api/opportunities/<id>                                      #
# ------------------------------------------------------------------ #

@opportunities_bp.delete("/<int:opportunity_id>")
@jwt_required()
def delete_opportunity_route(opportunity_id: int):
    """Permanently delete an opportunity that belongs to the logged-in admin."""
    admin_id = _admin_id()
    try:
        delete_opportunity(opportunity_id, admin_id)
    except OpportunityNotFoundError as exc:
        return error(str(exc), status=404)

    return success(message="Opportunity deleted successfully.")