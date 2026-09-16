from fastapi import FastAPI

from backend.app.api.alarm import router as alarm_router
from backend.app.api.equipment import router as equipment_router
from backend.app.api.sensor import router as sensor_router
from backend.app.api.lot import router as lot_router
from backend.app.api.maintenance import router as maintenance_router


app = FastAPI(
    title="FabOps AI Agent",
    description="MES API for Fab equipment data",
    version="0.1.0",
)


app.include_router(equipment_router)
app.include_router(alarm_router)
app.include_router(sensor_router)
app.include_router(lot_router)
app.include_router(maintenance_router)
@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}