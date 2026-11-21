import logging
import time

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.router import router
from app.core.config import settings
from app.core.db import get_db
from app.core.observability import DB_UP, configure_logging, observability_middleware

configure_logging()
logger = logging.getLogger("cashbacker.app")

app = FastAPI(
    title="CashBacker API",
    version="0.1.0",
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)
app.middleware("http")(observability_middleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)
app.include_router(router)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    start = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        DB_UP.set(1)
        return {
            "status": "ok",
            "version": app.version,
            "checks": {
                "database": {"status": "ok", "latency_ms": latency_ms},
            },
        }
    except Exception:
        DB_UP.set(0)
        logger.exception("healthcheck_database_failed")
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "version": app.version,
                "checks": {
                    "database": {"status": "error"},
                },
            },
        )


@app.get("/metrics", include_in_schema=False)
def metrics(_: Request):
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
