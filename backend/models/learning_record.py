import uuid
from datetime import datetime

from sqlalchemy import (
    String,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    text,
    func
)

from sqlalchemy import Uuid as UUID, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class LearningRecord(Base):

    __tablename__ = "learning_records"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', "
            "'completed', 'failed')",
            name="ck_learning_record_status"
        ),
    )

    # Unique learning record ID
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # One learning record per resolution
    resolution_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "resolutions.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        unique=True
    )

    # Unique Hindsight document identifier
    document_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True
    )

    # Whether the attempted solution worked
    successful: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    # Current learning operation status
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default=text("'pending'")
    )

    # SHA-256 fingerprint of feedback payload
    payload_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    # Store the completed feedback response
    feedback_result: Mapped[dict | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=True
    )

    # Creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Last update timestamp
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )