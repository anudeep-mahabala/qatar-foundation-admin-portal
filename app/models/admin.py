"""
Admin user model.
Stores admin account data and hashed passwords.
"""
from datetime import datetime, timezone
from ..extensions import db, bcrypt


class Admin(db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # ------------------------------------------------------------------ #
    #  Password helpers                                                    #
    # ------------------------------------------------------------------ #

    def set_password(self, plain_password: str) -> None:
        """Hash and store the password."""
        self.password_hash = bcrypt.generate_password_hash(plain_password).decode(
            "utf-8"
        )

    def check_password(self, plain_password: str) -> bool:
        """Return True if *plain_password* matches the stored hash."""
        return bcrypt.check_password_hash(self.password_hash, plain_password)

    # ------------------------------------------------------------------ #
    #  Serialisation                                                       #
    # ------------------------------------------------------------------ #

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Admin id={self.id} email={self.email!r}>"