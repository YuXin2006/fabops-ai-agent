from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
#ConfigDict(from_attributes=True)让pydantic直接从sqlalchemy model对象读取属性
    id: int
    name: str
    type: str
    status: str
    location: str


class AlarmResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    alarm_code: str
    message: str
    timestamp: datetime
    severity: str


class SensorDataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    timestamp: datetime
    pressure: float
    temperature: float
    rf_power: float
    pump_current: float


class MaintenanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    maintenance_type: str
    description: str
    timestamp: datetime


class LotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    process: str
    cycle_time: float
    status: str
    timestamp: datetime