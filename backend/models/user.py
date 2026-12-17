
import uuid

from sqlalchemy import String, DateTime, text
from sqlalchemy import Uuid as UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    full_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    role: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        server_default=text("'engineer'")
    )

    created_at: Mapped[object | None] = mapped_column(
        DateTime(),
        nullable=True,
        server_default=text("CURRENT_TIMESTAMP")
    )

    reported_incidents: Mapped[list["Incident"]] = relationship(
        back_populates="reporter",
        foreign_keys="Incident.reported_by"
    )

    verified_resolutions: Mapped[list["Resolution"]] = relationship(
        back_populates="verifier",
        foreign_keys="Resolution.verified_by"
    )
