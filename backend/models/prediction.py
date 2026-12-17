
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Numeric,
    text
)
from sqlalchemy import Uuid as UUID, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incidents.id"),
        nullable=False
    )

    predicted_category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    predicted_severity: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    confidence: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True
    )

    model_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    prediction_details: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=True
    )

    created_at: Mapped[object | None] = mapped_column(
        DateTime(),
        nullable=True,
        server_default=text("CURRENT_TIMESTAMP")
    )

    incident: Mapped["Incident"] = relationship(
        back_populates="predictions"
    )
