from fastapi import APIRouter
from datetime import datetime
import logging
from app.core.database import db as core_db

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/")
async def root():
    logger.info("Root endpoint accessed")
    return {
        "service": "Task Service",
        "version": "1.0.0",
        "description": "Микросервис для управления заявками АХО академии",
        "endpoints": {
            "api_v1": "/api/v1/tasks",
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health"
        },
        "database_status": "connected" if core_db.client else "disconnected"
    }

@router.get("/health")
async def health_check():
    db_status = "connected"
    try:
        if core_db.client:
            await core_db.client.admin.command('ping')
        else:
            db_status = "disconnected"
    except Exception as e:
        db_status = "error"
        logger.error(f"Health check DB error: {e}")

    status = "healthy" if db_status == "connected" else "unhealthy"
    logger.info(f"Health check: {status}")
    return {
        "status": status,
        "service": "task-service",
        "version": "1.0.0",
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat()
    }
