# CashBacker («Советник»)

Веб-сервис подбора банковских карт с максимальным кэшбэком для конкретной покупки: калькулятор «у кассы», управление своими картами, настройка повышенных категорий и месячных лимитов, каталог карт и аккаунты пользователей.

## Структура проекта

```text
.
├── backend/                  # FastAPI + SQLAlchemy + SQLite/PostgreSQL
│   ├── app/
│   │   ├── api/              # Зависимости и роуты (/api/v1/*)
│   │   ├── core/             # Конфигурация, БД, безопасность (Argon2), наблюдаемость
│   │   ├── services/         # Расчёт кэшбэка, ранжирование, сериализация
│   │   ├── init_db.py        # Инициализация и аддитивная миграция схемы БД
│   │   ├── main.py           # Точка входа FastAPI (/health, /metrics, /api/v1/*)
│   │   ├── models.py         # ORM-модели
│   │   └── schemas.py        # Pydantic-схемы
│   ├── migrations/           # SQL-миграции для PostgreSQL
│   ├── scripts/seed.py       # Начальное заполнение банков, категорий, карт и правил
│   ├── tests/                # Юнит-, интеграционные и observability-тесты
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/                 # React 18 + TypeScript + Vite + TanStack Query
│   ├── src/
│   │   ├── api/              # HTTP-клиент и автономный mock-режим
│   │   ├── components/       # Переиспользуемые компоненты, включая InteractivePiggyBank
│   │   ├── data/             # Локальные справочники, включая подсказки по магазинам
│   │   ├── screens/          # Лендинг, «Быстрый расчёт», «Мои карты», «Каталог»
│   │   ├── types/            # Типы API
│   │   └── utils/            # Форматирование чисел, дат и периодов
│   ├── Dockerfile
│   └── nginx.conf            # Проксирование /api/, /health, /grafana/ + security headers
├── monitoring/               # Prometheus, Loki, Promtail, автодашборд Grafana
├── scripts/backup_db.sh      # Резервное копирование PostgreSQL (pg_dump)
├── doxc/                     # Архитектура, план MVP и карта пользовательских историй
└── docker-compose.yml        # PostgreSQL + backend + frontend + Prometheus/Loki/Grafana
```

## Документация проекта

- [Архитектура системы](doxc/CashBacker_Architecture_Documentation.md) — актуальное описание реализации.
- [План MVP](doxc/specification.md) — первоначальный план разработки.
- [Карта пользовательских историй](doxc/user-story-map.md).

## Ручной запуск для разработки

### Backend

```bash
py -m venv .venv
.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
cd backend
..\.venv\Scripts\python.exe -m app.init_db
..\.venv\Scripts\python.exe scripts\seed.py
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

При локальной разработке по HTTP задайте для backend `SESSION_COOKIE_SECURE=false` и `ENABLE_DOCS=true`. После этого Swagger доступен на `http://127.0.0.1:8000/docs`.

Запуск тестов:

```bash
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

По умолчанию используется HTTP-режим (`VITE_API_MODE=http` в `frontend/.env.example`) с проксированием `/api` на `http://localhost:8000`. Для автономной работы без бэкенда задайте `VITE_API_MODE=mock`.

## Запуск в Docker (production / staging)

Скопируйте `.env.example` в `.env` и задайте надёжный `POSTGRES_PASSWORD` (для локального запуска по HTTP без HTTPS-прокси укажите `SESSION_COOKIE_SECURE=false`; за HTTPS / Teleport оставляйте `SESSION_COOKIE_SECURE=true`):

```bash
cp .env.example .env
docker compose up -d --build
```

- Frontend UI: `http://localhost` (порт `80`)
- Swagger UI: `http://localhost/docs` (и ReDoc на `http://localhost/redoc`, схема OpenAPI на `http://localhost/openapi.json`)
- Grafana (метрики Prometheus + JSON-логи Loki): `http://localhost/grafana/` (логин `admin`, пароль из `GRAFANA_ADMIN_PASSWORD` или `POSTGRES_PASSWORD`)
- Healthcheck (с проверкой PostgreSQL `SELECT 1`): `GET /health` (`http://localhost/health`)
- Prometheus-метрики: `GET /metrics` (внутри Docker-сети на `backend:8000/metrics`)
- Swagger Docs: включён по умолчанию (`ENABLE_DOCS=true`), при необходимости можно отключить в `.env` (`ENABLE_DOCS=false`). Статические спецификации сохранены в `docs/openapi.json` и `docs/openapi.yaml` (обновляются скриптом `python backend/scripts/export_openapi.py`).

## Резервное копирование БД и миграции

- Для создания дампа PostgreSQL в Docker используйте:
  ```bash
  sh scripts/backup_db.sh
  ```
- Восстановление из дампа:
  ```bash
  gunzip -c backups/cashbacker_YYYYMMDD_HHMMSS.sql.gz | docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
  ```
- Миграции в `backend/app/init_db.py` и `backend/migrations/` строятся аддитивно (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`), чтобы сохранять совместимость при откате кода без потери данных; перед структурными изменениями рекомендуется снимать дамп через `scripts/backup_db.sh`.

## Основные API endpoints

- `GET /health` - проверка готовности сервиса и соединения с БД (`SELECT 1`);
- `GET /api/v1/categories`, `GET /api/v1/cards`, `GET /api/v1/cards/{card_id}` - справочники и условия карт;
- `POST /api/v1/recommendations` - расчёт и ранжирование карт (`Decimal`, `FLOOR_RUB`, `ALL_PURCHASES` fallback, режимы `my_cards` и `all`, `better_catalog_offer`);
- `GET/POST/PATCH/DELETE /api/v1/my-cards` - кошелёк пользователя, выбранные категории и использованный лимит;
- `GET/POST /api/v1/stats` - учёт покупок и статистика начисленного кэшбэка за месяц;
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `DELETE /api/v1/auth/me` - аккаунты с `Argon2` (`pwdlib`) и `HttpOnly` cookie-сессией.

## Лицензия

Проект распространяется под лицензией **MIT** ([LICENSE](LICENSE)) — при использовании кода обязательно сохраняйте указание автора (Lipisin23).
