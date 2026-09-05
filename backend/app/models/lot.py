'''
lot
--------------------------------
id                int         primary key
equipment_id      int foreign key references equipment.id
process           varchar(50) 
cycle_time        float
status            varchar(30) 
timestamp         datetime
'''
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Lot(Base):
    __tablename__ = "lot"

    id: Mapped[int] = mapped_column(primary_key=True)

    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipment.id"),
        nullable=False,
        index=True,
    )

    process: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    cycle_time: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
    )

    equipment = relationship(
        "Equipment",
        back_populates="lots",
    )