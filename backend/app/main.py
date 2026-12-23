from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import (
    APP_NAME,
    APP_VERSION,
    API_PREFIX,
    ALLOWED_ORIGINS,
)

from backend.app.services.dataset_service import initialize_storage

from backend.app.api.routes import health, datasets, anomaly, temporal_anomaly, research


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_storage()
    yield


app = FastAPI(
    title=APP_NAME,
    description=(
        "Backend API for solar PV monitoring, "
        "dataset ingestion and AI-based fault analysis."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    health.router,
    prefix=API_PREFIX,
)

app.include_router(
    datasets.router,
    prefix=API_PREFIX,
)

app.include_router(
    anomaly.router,
    prefix=API_PREFIX,
)

app.include_router(
    temporal_anomaly.router,
    prefix=API_PREFIX,
)


app.include_router(research.router, prefix=API_PREFIX)

@app.get("/")
def root():
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "documentation": "/docs"
    }



