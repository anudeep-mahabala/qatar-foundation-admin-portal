"""
Password reset token model.
Each row represents a single-use, time-limited reset link.
"""
import secrets
from datetime import datetime, timezone, timedelta
from ..extensions import db


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token = db.Column(db.String(128), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    admin = db.relationship("Admin", backref=db.backref("reset_tokens", lazy=True))

    # ------------------------------------------------------------------ #
    #  Class helpers                                                       #
    # ------------------------------------------------------------------ #

    @classmethod
    def create_for_admin(cls, admin_id: int, ttl_seconds: int = 3600) -> "PasswordResetToken":
        """Generate a new reset token for the given admin."""
        token_value = secrets.token_urlsafe(64)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        return cls(admin_id=admin_id, token=token_value, expires_at=expires_at)

    # ------------------------------------------------------------------ #
    #  Instance helpers                                                    #
    # ------------------------------------------------------------------ #

    def is_valid(self) -> bool:
        """Return True if the token has not been used and has not expired."""
        now = datetime.now(timezone.utc)
        return not self.used and self.expires_at > now

    def mark_used(self) -> None:
        self.used = True

    def __repr__(self) -> str:
        return (
            f"<PasswordResetToken id={self.id} admin_id={self.admin_id} "
            f"used={self.used} expires_at={self.expires_at}>"
        )