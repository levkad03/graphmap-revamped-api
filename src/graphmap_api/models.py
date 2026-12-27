from advanced_alchemy.base import UUIDAuditBase
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


class Threat(UUIDAuditBase):
    """A threat zone that routes must avoid."""

    __tablename__ = "threats"

    name: Mapped[str | None] = mapped_column(String(100))
    # Polygon vertices as [lat, lon] pairs, same order as the core's /route API
    polygon: Mapped[list[list[float]]] = mapped_column(JSONB)
