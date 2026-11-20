# CashBacker («Советник»)

Веб-сервис подбора банковских карт с максимальным кэшбэком для конкретной покупки: калькулятор «у кассы», управление своими картами, настройка повышенных категорий и месячных лимитов, каталог карт и аккаунты пользователей.

## Структура проекта

```text
.
├── backend/                  # FastAPI + SQLAlchemy + SQLite/PostgreSQL
│   ├── app/
│   │   ├── api/              # Зависимости и роуты (/api/v1/*)
│   │   ├── core/             # Конфигурация, подключение к БД, безопасность (Argon2)
│   │   ├── services/         # Расчёт кэшбэка, ранжирование, сериализация
│   │   ├── init_db.py        # Инициализация и миграция схемы БД
│   │   ├── main.py           # Точка входа FastAPI
│   │   ├── models.py         # ORM-модели
│   │   └── schemas.py        # Pydantic-схемы
│   ├── migrations/           # SQL-миграции для PostgreSQL
│   ├── scripts/seed.py       # Начальное заполнение банков, категорий, карт и правил
│   ├── tests/                # Юнит- и интеграционные тесты
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/                 # React 18 + TypeScript + Vite + TanStack Query
│   ├── src/
│   │   ├── api/              # HTTP-клиент и автономный mock-режим
│   │   ├── components/       # Модальные окна и иконки
│   │   ├── screens/          # Экраны: «Быстрый расчёт», «Мои карты», «Каталог»
│   │   ├── types/            # Типы API
│   │   └── utils/            # Форматирование чисел, дат и периодов
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml        # PostgreSQL 16 + backend + frontend
└── start.bat                 # Быстрый локальный запуск на Windows
```

## Быстрый старт (Windows)

Запустите [`start.bat`](start.bat) двойным кликом или из терминала:

- при первом запуске создаст виртуальное окружение `.venv` и установит зависимости;
- инициализирует `backend/cashbacker.db` и заполнит каталог карт (`11` банков, `10` категорий, `12` карт);
- запустит API (`http://127.0.0.1:8000`) и интерфейс (`http://localhost:5173`).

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

## Запуск в Docker

```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API / Swagger: `http://localhost:8000/docs`
- Healthcheck: `GET /health`

## Основные API endpoints

- `GET /api/v1/categories`, `GET /api/v1/cards`, `GET /api/v1/cards/{card_id}` — справочники и условия карт;
- `POST /api/v1/recommendations` — расчёт и ранжирование карт (`Decimal`, `FLOOR_RUB`, `ALL_PURCHASES` fallback, учёт лимитов и `better_catalog_offer`);
- `GET/POST/PATCH/DELETE /api/v1/my-cards` — кошелёк пользователя, выбранные категории и использованный лимит;
- `GET/POST /api/v1/stats` — учёт покупок и статистика начисленного кэшбэка за месяц;
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me` — аккаунты с `Argon2` (`pwdlib`) и `HttpOnly` cookie-сессией (с сохранением карт анонимной сессии при регистрации).
