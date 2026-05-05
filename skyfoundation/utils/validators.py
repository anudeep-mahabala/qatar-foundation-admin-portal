"""
Request validation utilities.
Returns clean data dicts or raises ValidationError with field-level messages.
"""
import re
from dataclasses import dataclass, field


EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MIN_PASSWORD_LENGTH = 8


@dataclass
class ValidationError(Exception):
    """Holds a dict of field_name -> error_message pairs."""
    errors: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"errors": self.errors}


def _require(errors: dict, key: str, value, message: str) -> None:
    if not value:
        errors[key] = message


def validate_signup(data: dict) -> dict:
    errors = {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""

    _require(errors, "full_name", full_name, "Full name is required.")

    if not email:
        errors["email"] = "Email is required."
    elif not EMAIL_RE.match(email):
        errors["email"] = "Please enter a valid email address."

    if not password:
        errors["password"] = "Password is required."
    elif len(password) < MIN_PASSWORD_LENGTH:
        errors["password"] = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."

    if not confirm_password:
        errors["confirm_password"] = "Please confirm your password."
    elif password and password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    if errors:
        raise ValidationError(errors=errors)

    return {"full_name": full_name, "email": email, "password": password}


def validate_login(data: dict) -> dict:
    errors = {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email:
        errors["email"] = "Email is required."
    elif not EMAIL_RE.match(email):
        errors["email"] = "Please enter a valid email address."

    _require(errors, "password", password, "Password is required.")

    if errors:
        raise ValidationError(errors=errors)

    remember_me = bool(data.get("remember_me", False))
    return {"email": email, "password": password, "remember_me": remember_me}


def validate_forgot_password(data: dict) -> dict:
    errors = {}
    email = (data.get("email") or "").strip().lower()

    if not email:
        errors["email"] = "Email is required."
    elif not EMAIL_RE.match(email):
        errors["email"] = "Please enter a valid email address."

    if errors:
        raise ValidationError(errors=errors)

    return {"email": email}


def validate_reset_password(data: dict) -> dict:
    errors = {}
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""

    _require(errors, "token", token, "Reset token is required.")

    if not new_password:
        errors["new_password"] = "New password is required."
    elif len(new_password) < MIN_PASSWORD_LENGTH:
        errors["new_password"] = (
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )

    if not confirm_password:
        errors["confirm_password"] = "Please confirm your new password."
    elif new_password and new_password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    if errors:
        raise ValidationError(errors=errors)

    return {"token": token, "new_password": new_password}