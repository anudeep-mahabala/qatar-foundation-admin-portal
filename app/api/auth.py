"""
Auth API Blueprint  —  /api/auth/*

Endpoints
---------
POST /api/auth/signup          Register a new admin
POST /api/auth/login           Authenticate and receive a JWT
POST /api/auth/forgot-password Request a password reset link
POST /api/auth/reset-password  Consume a reset token and set new password
GET  /api/auth/validate-reset  Check whether a reset token is still valid
GET  /api/auth/me              Return the current admin's profile (JWT required)
"""
import logging

from flask import Blueprint, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from ..services import (
    register_admin,
    login_admin,
    request_password_reset,
    reset_password,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidResetTokenError,
)
from ..models import Admin
from ..extensions import db as _db_session
from ..utils import (
    validate_signup,
    validate_login,
    validate_forgot_password,
    validate_reset_password,
    ValidationError,
    success,
    error,
)

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


# ------------------------------------------------------------------ #
#  POST /api/auth/signup                                               #
# ------------------------------------------------------------------ #

@auth_bp.post("/signup")
def signup():
    """
    Register a new admin account.

    Body (JSON):
        full_name, email, password, confirm_password
    """
    data = request.get_json(silent=True) or {}

    try:
        clean = validate_signup(data)
    except ValidationError as exc:
        return error("Validation failed.", errors=exc.errors, status=422)

    try:
        admin = register_admin(
            full_name=clean["full_name"],
            email=clean["email"],
            password=clean["password"],
        )
    except EmailAlreadyRegisteredError as exc:
        return error(str(exc), errors={"email": str(exc)}, status=409)

    return success(
        data={"admin": admin.to_dict()},
        message="Account created successfully. Please log in.",
        status=201,
    )


# ------------------------------------------------------------------ #
#  POST /api/auth/login                                                #
# ------------------------------------------------------------------ #

@auth_bp.post("/login")
def login():
    """
    Authenticate and return a JWT.

    Body (JSON):
        email, password, remember_me (bool, optional)
    """
    data = request.get_json(silent=True) or {}

    try:
        clean = validate_login(data)
    except ValidationError as exc:
        return error("Validation failed.", errors=exc.errors, status=422)

    try:
        token = login_admin(
            email=clean["email"],
            password=clean["password"],
            remember_me=clean["remember_me"],
            jwt_remember_me_expires=current_app.config["JWT_REMEMBER_ME_EXPIRES"],
        )
    except InvalidCredentialsError as exc:
        # Generic message — never reveal which field is wrong.
        return error(str(exc), status=401)

    admin = Admin.query.filter_by(email=clean["email"]).first()
    return success(
        data={
            "access_token": token,
            "admin": admin.to_dict(),
            "remember_me": clean["remember_me"],
        },
        message="Login successful.",
    )


# ------------------------------------------------------------------ #
#  POST /api/auth/forgot-password                                      #
# ------------------------------------------------------------------ #

@auth_bp.post("/forgot-password")
def forgot_password():
    """
    Request a password reset link.

    Always returns the same response regardless of whether the email
    is registered (privacy protection).

    Body (JSON):
        email
    """
    data = request.get_json(silent=True) or {}

    try:
        clean = validate_forgot_password(data)
    except ValidationError as exc:
        return error("Validation failed.", errors=exc.errors, status=422)

    # Fire-and-forget — result is only used for internal logging.
    request_password_reset(
        email=clean["email"],
        ttl_seconds=current_app.config["RESET_TOKEN_EXPIRES_SECONDS"],
    )

    # Always return the same message.
    return success(
        message=(
            "If that email is registered, you will receive a reset link shortly. "
            "The link expires after 1 hour."
        )
    )


# ------------------------------------------------------------------ #
#  GET /api/auth/validate-reset?token=<token>                         #
# ------------------------------------------------------------------ #

@auth_bp.get("/validate-reset")
def validate_reset():
    """
    Check whether a reset token is still valid without consuming it.
    Used by the frontend reset-password page before showing the form.
    """
    from app.models import PasswordResetToken

    token_value = request.args.get("token", "").strip()
    if not token_value:
        return error("Token is required.", status=400)

    token_obj = PasswordResetToken.query.filter_by(token=token_value).first()
    if not token_obj or not token_obj.is_valid():
        return error(
            "This reset link is invalid or has expired. Please request a new one.",
            status=400,
        )

    return success(message="Token is valid.")


# ------------------------------------------------------------------ #
#  POST /api/auth/reset-password                                       #
# ------------------------------------------------------------------ #

@auth_bp.post("/reset-password")
def do_reset_password():
    """
    Consume a reset token and set a new password.

    Body (JSON):
        token, new_password, confirm_password
    """
    data = request.get_json(silent=True) or {}

    try:
        clean = validate_reset_password(data)
    except ValidationError as exc:
        return error("Validation failed.", errors=exc.errors, status=422)

    try:
        reset_password(
            token_value=clean["token"],
            new_password=clean["new_password"],
        )
    except InvalidResetTokenError as exc:
        return error(str(exc), status=400)

    return success(message="Password updated successfully. Please log in.")


# ------------------------------------------------------------------ #
#  GET /api/auth/me  (protected)                                       #
# ------------------------------------------------------------------ #

@auth_bp.get("/me")
@jwt_required()
def me():
    """Return the current admin's profile. Requires a valid JWT."""
    admin_id = int(get_jwt_identity())
    admin = _db_session.session.get(Admin, admin_id)

    if not admin or not admin.is_active:
        return error("Admin account not found or inactive.", status=404)

    return success(data={"admin": admin.to_dict()})