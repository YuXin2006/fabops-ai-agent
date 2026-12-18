from fastapi import FastAPI, Request, HTTPException

import logging
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.alarm import router as alarm_router
from backend.app.api.equipment import router as equipment_router
from backend.app.api.sensor import router as sensor_router
from backend.app.api.lot import router as lot_router
from backend.app.api.maintenance import router as maintenance_router
from backend.app.api.agent import router as agent_router
from backend.app.logging_config import setup_logging

setup_logging()

logger=logging.getLogger(__name__)

app = FastAPI(
    title="FabOps AI Agent",
    description="MES API for Fab equipment data",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"^https?://("
        r"localhost"
        r"|127\.0\.0\.1"
        r"|\[::1\]"
        r"|192\.168\.\d{1,3}\.\d{1,3}"
        r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
        r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
        r")(:\d+)?$"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(equipment_router)
app.include_router(alarm_router)
app.include_router(sensor_router)
app.include_router(lot_router)
app.include_router(maintenance_router)
app.include_router(agent_router)



@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    logger.warning(
        "HTTP error: %s %s -> %s",
        request.method,
        request.url.path,
        exc.status_code,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
        },
    )






@app.exception_handler(Exception)
async def global_exception_handler(request, exc) ->JSONResponse :
    logger.exception(
        "Unhandled exception: %s %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
        },
    )
    
    
    
    
    
    
    
@app.get("/health")
def health_check() -> dict[str, str]:
    logger.info("Health check")
    return {"status": "ok"}