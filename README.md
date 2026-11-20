# CashBacker backend

MVP backend для советника по банковскому кэшбэку: FastAPI, SQLAlchemy и PostgreSQL 16.

## Запуск

```bash
cp .env.example .env
docker compose up --build
```

API-документация: `http://localhost:8000/docs`, проверка: `GET /health`.

Основные endpoints:

- `GET /api/v1/categories`, `GET /api/v1/cards`;
- `POST /api/v1/recommendations` — `category_code`, `amount_rub`, `scope`;
- `POST /api/v1/session` — создаёт анонимную HTTP-only session cookie;
- CRUD для `/api/v1/my-cards` и обновление месячного лимита.

Расчёт использует Decimal, FLOOR до рублей, fallback `ALL_PURCHASES`, valid_from/valid_to, месячный cap и детерминированную сортировку.
