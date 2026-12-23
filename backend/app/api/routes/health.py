from fastapi import APIRouter

from backend.app.core.config import APP_NAME, APP_VERSION

router = APIRouter(tags=["System Health"])


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": APP_NAME,
        "version": APP_VERSION,
        "message": "Backend API is running."
    }
