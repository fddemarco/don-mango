from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.observability import configure_logging, request_logging
from app.routers import cron, data, health, insights, pipelines, promotions, runs, transform


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="Don Mango")
    app.middleware("http")(request_logging)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api = APIRouter(prefix="/api")
    for module in [health, promotions, insights, pipelines, runs, data, cron, transform]:
        api.include_router(module.router)
    app.include_router(api)
    return app


# Vercel's Python runtime serves this `app` (entrypoint: backend/app/main.py).
app = create_app()
