'''
sensor_data
--------------------------------
id           int         primary key
equipment_id int         foreign key references equipment.id
timestamp    datetime       
pressure     float       
temperature  float 
rf_power     float 
pump_current float 
'''
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class SensorData(Base):
    __tablename__ = "sensor_data"

    id: Mapped[int] = mapped_column(primary_key=True)

    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipment.id"),
        nullable=False,
        index=True,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
    )

    pressure: Mapped[float] = mapped_column(Float, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)
    rf_power: Mapped[float] = mapped_column(Float, nullable=False)
    pump_current: Mapped[float] = mapped_column(Float, nullable=False)

    equipment = relationship(
        "Equipment",
        back_populates="sensor_data",
    )