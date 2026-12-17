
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


class IncidentLog(Base):
    __tablename__ = "incident_logs"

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

    log_message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    log_level: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    source: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    created_at: Mapped[object | None] = mapped_column(
        DateTime(),
        nullable=True,
        server_default=text("now()")
    )

    incident: Mapped["Incident"] = relationship(
        back_populates="logs"
    )
