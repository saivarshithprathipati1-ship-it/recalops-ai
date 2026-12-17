
import uuid

from sqlalchemy import (
    String,
    Text,
    DateTime,
    ForeignKey,
    text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    severity: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        server_default=text("'medium'")
    )

    status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
        server_default=text("'open'")
    )

    service_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    reported_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )

    created_at: Mapped[object | None] = mapped_column(
        DateTime(),
        nullable=True,
        server_default=text("now()")
    )

    updated_at: Mapped[object | None] = mapped_column(
        DateTime(),
        nullable=True,
        server_default=text("now()")
    )

    reporter: Mapped["User | None"] = relationship(
        back_populates="reported_incidents",
        foreign_keys=[reported_by]
    )

    logs: Mapped[list["IncidentLog"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan"
    )

    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan"
    )

    resolutions: Mapped[list["Resolution"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan"
    )
