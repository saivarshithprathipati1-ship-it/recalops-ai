
import uuid

from sqlalchemy import (
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Resolution(Base):
    __tablename__ = "resolutions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incidents.id"),
        nullable=False
    )

    root_cause: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    resolution_steps: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    verified: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        server_default=text("false")
    )

    verified_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )

    created_at: Mapped[object | None] = mapped_column(
        DateTime(),
        nullable=True,
        server_default=text("now()")
    )

    incident: Mapped["Incident"] = relationship(
        back_populates="resolutions"
    )

    verifier: Mapped["User | None"] = relationship(
        back_populates="verified_resolutions",
        foreign_keys=[verified_by]
    )
