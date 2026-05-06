"""
Opportunity model.
Each opportunity belongs to one admin and stores all form fields.
"""
from datetime import datetime, timezone
from ..extensions import db


class Opportunity(db.Model):
    __tablename__ = "opportunities"

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("admins.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Core fields
    name = db.Column(db.String(255), nullable=False)
    duration = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.String(50), nullable=False)   # stored as ISO date string
    description = db.Column(db.Text, nullable=False)
    skills = db.Column(db.Text, nullable=False)             # comma-separated
    category = db.Column(db.String(100), nullable=False)
    future_opportunities = db.Column(db.Text, nullable=False)
    max_applicants = db.Column(db.Integer, nullable=True)   # optional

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

    # Relationship
    admin = db.relationship("Admin", backref=db.backref("opportunities", lazy=True))

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def skills_list(self) -> list[str]:
        """Return skills as a Python list."""
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "admin_id": self.admin_id,
            "name": self.name,
            "duration": self.duration,
            "start_date": self.start_date,
            "description": self.description,
            "skills": self.skills_list(),
            "category": self.category,
            "future_opportunities": self.future_opportunities,
            "max_applicants": self.max_applicants,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Opportunity id={self.id} name={self.name!r} admin_id={self.admin_id}>"