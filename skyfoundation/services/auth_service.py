"""
Authentication service.
Contains all business logic for sign-up, login, and password reset.
No Flask request/response objects here — only pure Python.
"""
import logging
from datetime import timedelta

from flask_jwt_extended import create_access_token

from ..extensions import db
from ..models.admin import Admin
from ..models.password_reset import PasswordResetToken

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ #
#  Sign Up                                                             #
# ------------------------------------------------------------------ #

class EmailAlreadyRegisteredError(Exception):
    """Raised when a sign-up attempt uses an already-registered email."""


def register_admin(full_name: str, email: str, password: str) -> Admin:
    """
    Create a new Admin account.

    Raises:
        EmailAlreadyRegisteredError: if the email is taken.
    """
    email = email.lower().strip()

    if Admin.query.filter_by(email=email).first():
        raise EmailAlreadyRegisteredError(
            "An account with this email already exists."
        )

    admin = Admin(full_name=full_name.strip(), email=email)
    admin.set_password(password)

    db.session.add(admin)
    db.session.commit()
    logger.info("New admin registered: %s (id=%s)", email, admin.id)
    return admin


# ------------------------------------------------------------------ #
#  Login                                                               #
# ------------------------------------------------------------------ #

class InvalidCredentialsError(Exception):
    """Raised when email/password do not match any account."""


def login_admin(email: str, password: str, remember_me: bool, jwt_remember_me_expires: timedelta) -> str:
    """
    Validate credentials and return a signed JWT access token.

    Raises:
        InvalidCredentialsError: on any mismatch (generic — does not
            reveal whether the email or password is wrong).
    """
    email = email.lower().strip()
    admin = Admin.query.filter_by(email=email, is_active=True).first()

    if not admin or not admin.check_password(password):
        raise InvalidCredentialsError("Invalid email or password.")

    expires_delta = jwt_remember_me_expires if remember_me else None
    token = create_access_token(
        identity=str(admin.id),
        additional_claims={"email": admin.email, "full_name": admin.full_name},
        expires_delta=expires_delta,
    )
    logger.info("Admin logged in: %s (id=%s, remember=%s)", email, admin.id, remember_me)
    return token


# ------------------------------------------------------------------ #
#  Forgot / Reset Password                                             #
# ------------------------------------------------------------------ #

def request_password_reset(email: str, ttl_seconds: int) -> str | None:
    """
    Generate a reset token if the email is registered.

    Always returns the *same* generic message string regardless of
    whether the email exists (privacy-safe).

    Returns the reset URL (for internal logging only — never sent to
    the caller in a way that reveals whether the account exists).
    """
    email = email.lower().strip()
    admin = Admin.query.filter_by(email=email, is_active=True).first()

    if admin:
        # Invalidate any previous unused tokens for this admin.
        PasswordResetToken.query.filter_by(admin_id=admin.id, used=False).delete()

        token_obj = PasswordResetToken.create_for_admin(admin.id, ttl_seconds=ttl_seconds)
        db.session.add(token_obj)
        db.session.commit()

        reset_url = f"http://localhost:5000/reset-password?token={token_obj.token}"
        logger.info(
            "[PASSWORD RESET] admin_id=%s email=%s token=%s url=%s",
            admin.id, email, token_obj.token, reset_url,
        )
        return reset_url

    # Email not found — log quietly, return nothing (caller still shows success).
    logger.debug("[PASSWORD RESET] Email not registered: %s", email)
    return None


class InvalidResetTokenError(Exception):
    """Raised when a password reset token is missing, expired, or already used."""


def reset_password(token_value: str, new_password: str) -> None:
    """
    Consume the reset token and update the admin's password.

    Raises:
        InvalidResetTokenError: if the token is invalid or expired.
    """
    token_obj = PasswordResetToken.query.filter_by(token=token_value).first()

    if not token_obj or not token_obj.is_valid():
        raise InvalidResetTokenError(
            "This reset link is invalid or has expired. Please request a new one."
        )

    token_obj.admin.set_password(new_password)
    token_obj.mark_used()
    db.session.commit()
    logger.info(
        "[PASSWORD RESET] Password updated for admin_id=%s", token_obj.admin_id
    )