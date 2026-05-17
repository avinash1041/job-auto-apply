import uuid
from sqlalchemy import String, Integer, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.database import Base


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    preferred_roles: Mapped[str | None] = mapped_column(Text, default="[]")
    preferred_locations: Mapped[str | None] = mapped_column(Text, default="[]")
    work_type: Mapped[str | None] = mapped_column(String(20), default="any")
    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)
    daily_limit: Mapped[int] = mapped_column(Integer, default=50)
    naukri_email: Mapped[str | None] = mapped_column(String(255))
    naukri_password: Mapped[str | None] = mapped_column(String(255))
    linkedin_email: Mapped[str | None] = mapped_column(String(255))
    linkedin_password: Mapped[str | None] = mapped_column(String(255))

    user = relationship("User", back_populates="preferences")
