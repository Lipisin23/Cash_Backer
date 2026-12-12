import logging
import time

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.router import router
from app.core.config import settings
from app.core.db import get_db
from app.core.observability import DB_UP, configure_logging, observability_middleware
from app.schemas import HealthOut

configure_logging()
logger = logging.getLogger("cashbacker.app")

API_DESCRIPTION = """
REST API сервиса **CashBacker («Советник»)** — калькулятор подбора банковских карт с максимальным кэшбэком.

### Аутентификация
- Для работы с кошельком (`/api/v1/my-cards`), статистикой (`/api/v1/stats`), аккаунтом (`/api/v1/auth/me`, `/api/v1/auth/logout`) и режимом `scope="my_cards"` в `/api/v1/recommendations` используется `HttpOnly` cookie **`session_token`**.
- Cookie устанавливается автоматически сервером при вызове `POST /api/v1/auth/register` или `POST /api/v1/auth/login`.
- При тестировании в Swagger UI достаточно выполнить вход через `/api/v1/auth/login` (браузер автоматически сохранит cookie для последующих запросов).

### Правила расчёта кэшбэка
- Округление: **`FLOOR_RUB`** (отбрасывание копеек до целого рубля вниз).
- Учитываются сроки действия правил (`valid_from` / `valid_to`), минимальная сумма чека, необходимость ежемесячного выбора категории и остаток месячного лимита.
- Если прямая категория не поддерживается или не выбрана, применяется базовая ставка `ALL_PURCHASES` (если предусмотрена условиями карты).
""".strip()

OPENAPI_TAGS = [
    {
        "name": "auth",
        "description": "Регистрация, вход, выход и управление аккаунтом (Argon2 + HttpOnly cookie-сессии).",
    },
    {
        "name": "catalog",
        "description": "Справочник категорий покупок и каталог банковских карт с условиями кэшбэка.",
    },
    {
        "name": "recommendations",
        "description": "Калькулятор и ранжирование карт по максимальному кэшбэку для покупки.",
    },
    {
        "name": "wallet",
        "description": "Кошелёк пользователя («Мои карты»), настройка выбранных категорий и месячных лимитов.",
    },
    {
        "name": "stats",
        "description": "Учёт совершённых покупок и статистика начисленного кэшбэка за текущий месяц.",
    },
    {
        "name": "voice",
        "description": "Локальное распознавание речи (STT) и извлечение суммы, магазина и категории.",
    },
    {
        "name": "system",
        "description": "Служебные эндпоинты проверки готовности сервиса.",
    },
]

_REQUIRED_AUTH_OPERATIONS: set[tuple[str, str]] = {
    ("post", "/api/v1/auth/logout"),
    ("get", "/api/v1/auth/me"),
    ("delete", "/api/v1/auth/me"),
    ("get", "/api/v1/my-cards"),
    ("post", "/api/v1/my-cards"),
    ("delete", "/api/v1/my-cards/{item_id}"),
    ("patch", "/api/v1/my-cards/{user_card_id}"),
    ("patch", "/api/v1/my-cards/{user_card_id}/limit"),
    ("get", "/api/v1/stats"),
    ("post", "/api/v1/stats"),
}

_OPTIONAL_AUTH_OPERATIONS: set[tuple[str, str]] = {
    ("post", "/api/v1/auth/register"),
    ("post", "/api/v1/recommendations"),
}

app = FastAPI(
    title="CashBacker («Советник») API",
    version="0.1.0",
    description=API_DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
    servers=[{"url": "/", "description": "Текущий сервер"}],
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
    swagger_ui_parameters={
        "persistAuthorization": True,
        "displayRequestDuration": True,
        "docExpansion": "list",
        "filter": True,
    },
)


def custom_openapi() -> dict:
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
        servers=app.servers,
    )
    components = schema.setdefault("components", {})
    security_schemes = components.setdefault("securitySchemes", {})
    security_schemes["CookieAuth"] = {
        "type": "apiKey",
        "in": "cookie",
        "name": "session_token",
        "description": (
            "HttpOnly cookie сессии. Устанавливается автоматически после успешного "
            "вызова POST /api/v1/auth/login или POST /api/v1/auth/register."
        ),
    }

    for path, path_item in schema.get("paths", {}).items():
        for method, operation in path_item.items():
            if not isinstance(operation, dict):
                continue
            key = (method.lower(), path)
            if key in _REQUIRED_AUTH_OPERATIONS:
                operation["security"] = [{"CookieAuth": []}]
            elif key in _OPTIONAL_AUTH_OPERATIONS:
                operation["security"] = [{"CookieAuth": []}, {}]

    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi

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


@app.get(
    "/health",
    tags=["system"],
    summary="Проверка готовности сервиса",
    description="Выполняет пробный запрос к базе данных (`SELECT 1`) и возвращает статус сервиса.",
    response_model=HealthOut,
    responses={
        503: {
            "model": HealthOut,
            "description": "База данных недоступна (статус `degraded`)",
        }
    },
)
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
