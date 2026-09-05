'''
equipment
--------------------------------
id
name
type
status
location
'''
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    location: Mapped[str] = mapped_column(String(50), nullable=False)

    alarms = relationship("Alarm", back_populates="equipment")
    sensor_data = relationship("SensorData", back_populates="equipment")
    maintenance_records = relationship(
        "Maintenance",
        back_populates="equipment",
    )
    lots = relationship("Lot", back_populates="equipment")