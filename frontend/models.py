"""ORM models mirrored from the backend schema."""
from __future__ import annotations

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class SalesCaller(Base):
    """Sales team member who makes calls."""

    __tablename__ = "sales_callers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    languages: Mapped[str | None] = mapped_column(String(255), nullable=True)
    assigned_states: Mapped[str | None] = mapped_column(String(255), nullable=True)
    daily_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    leads: Mapped[list["Lead"]] = relationship(back_populates="assigned_caller")


class Lead(Base):
    """Lead record."""

    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    timestamp: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    assigned_caller_id: Mapped[int | None] = mapped_column(ForeignKey("sales_callers.id"), nullable=True)

    assigned_caller: Mapped[SalesCaller | None] = relationship(back_populates="leads")
