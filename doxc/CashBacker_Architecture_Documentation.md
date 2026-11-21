# CashBacker («Советник»): архитектурная документация

Документ описывает реализованную систему, её компоненты, API, модель данных, расчёт кэшбэка, безопасность и эксплуатацию. Это описание кода, а не первоначальный трёхдневный план MVP из [`specification.md`](specification.md).

| Параметр | Значение |
| --- | --- |
| Приложение | CashBacker / «Советник» |
| Ветка приложения | `app` |
| Проверенная версия приложения | `cc4beff` — Add Prometheus alerts, OpenAPI docs/Swagger, wallet error handling, and CI backup/healthcheck |
| Дата проверки | 21.11.2026 |
| Документация | `doxc/CashBacker_Architecture_Documentation.md` |

> В GitLab ветка `main` указана как ветка по умолчанию, а приложение и актуальная документация ведутся в `app`.

## Содержание

1. [Обзор и сценарии](#1-обзор-и-сценарии)
2. [Архитектура](#2-архитектура)
3. [Структура репозитория](#3-структура-репозитория)
4. [Frontend](#4-frontend)
5. [Backend и API](#5-backend-и-api)
6. [Расчёт кэшбэка](#6-расчёт-кэшбэка)
7. [Модель данных](#7-модель-данных)
8. [Авторизация и безопасность](#8-авторизация-и-безопасность)
9. [Наблюдаемость](#9-наблюдаемость)
10. [Запуск и доставка](#10-запуск-и-доставка)
11. [Тестирование](#11-тестирование)
12. [Ограничения](#12-ограничения)
13. [Развитие](#13-развитие)
14. [Сквозной сценарий](#14-сквозной-сценарий)

## 1. Обзор и сценарии

CashBacker рассчитывает ожидаемый кэшбэк для заданных категории и суммы покупки и возвращает объяснимый рейтинг активных банковских карт. Пользователь может сравнить весь каталог или только карты своего кошелька.

Основные сценарии:

- **Гостевой расчёт:** выбрать категорию или найти магазин в локальном справочнике, указать сумму и сравнить карты каталога.
- **Авторизация:** зарегистрироваться или войти; backend создаёт cookie-сессию.
- **Личный кошелёк:** добавить или удалить карту, выбрать категории на месяц, указать использованный лимит.
- **Персональный расчёт:** сравнить свои карты и получить уведомление о более выгодном предложении из каталога.
- **Статистика:** записать покупку и посмотреть месячные расходы, кэшбэк и последние операции.
- **Каталог:** искать карту по банку или поисковой строке, смотреть условия и ссылку на оформление.

## 2. Архитектура

Система — клиент-серверное веб-приложение с REST API. В HTTP-режиме backend является источником истины для данных и расчёта. Mock-режим предназначен для автономной демонстрации интерфейса.

```mermaid
flowchart LR
    Browser[Браузер] -->|HTTP / JSON, cookie session_token| Nginx[Nginx: frontend и reverse proxy]
    Nginx -->|SPA| React[React SPA]
    Nginx -->|/api/* и /health| API[FastAPI :8000]
    Nginx -->|/grafana/*| Grafana[Grafana :3000]
    API --> DB[(PostgreSQL :5432)]
    Prometheus[Prometheus] -->|scrape /metrics| API
    DockerLogs[Docker logs] --> Promtail[Promtail] --> Loki[Loki] --> Grafana
```

| Компонент | Технологии | Ответственность |
| --- | --- | --- |
| Frontend | React 18, TypeScript, Vite, TanStack Query, lucide-react | UI, навигация, формы, состояние запросов, отображение результатов и ошибок |
| Reverse proxy | Nginx 1.27 Alpine | Раздача SPA, проксирование API/health/Grafana/OpenAPI docs, security headers и HTTP rate limits |
| Backend | FastAPI, Uvicorn, Pydantic 2, SQLAlchemy 2 | REST-контракты, авторизация, валидация, расчёт, сериализация и статистика |
| База данных | PostgreSQL 16; SQLite для разработки и тестов | Каталог, правила, пользователи, сессии, кошелёк, лимиты и операции |
| Наблюдаемость | Prometheus, Grafana, Loki, Promtail | Метрики API/БД/расчётов, структурированные логи, dashboards и диагностика |
| Доставка | GitLab CI/CD, Docker Compose, SSH | Проверки backend/frontend и развёртывание ветки `app` на VM |

## 3. Структура репозитория

```text
.
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI router, dependencies и routes
│   │   ├── core/             # config, DB, security, rate limit, observability
│   │   ├── services/         # расчёт кэшбэка и сериализация
│   │   ├── init_db.py        # инициализация и аддитивная миграция схемы
│   │   ├── main.py           # приложение FastAPI
│   │   ├── models.py         # ORM-модели
│   │   └── schemas.py        # Pydantic-схемы
│   ├── migrations/           # SQL-история миграций PostgreSQL
│   ├── scripts/seed.py       # идемпотентные демонстрационные данные
│   ├── scripts/export_openapi.py # экспорт OpenAPI JSON/YAML
│   └── tests/                # расчёт, API и observability
├── frontend/
│   ├── src/
│   │   ├── api/              # HTTP-клиент и mock server
│   │   ├── components/       # UI-компоненты, включая InteractivePiggyBank
│   │   ├── data/merchants.ts # локальные подсказки по магазинам
│   │   ├── screens/          # Landing, QuickCalc, MyCards, Catalog
│   │   ├── types/            # типы API
│   │   └── utils/            # форматирование
│   └── nginx.conf            # статический сервер и reverse proxy
├── monitoring/               # Prometheus, Loki, Promtail, Grafana
│   └── prometheus/alerts.yml # правила Prometheus Alerting
├── scripts/backup_db.sh      # резервное копирование PostgreSQL
├── docs/                     # экспортированные OpenAPI JSON/YAML
├── doxc/                     # архитектура, план MVP и user-story map
├── docker-compose.yml
└── .gitlab-ci.yml
```

Backend разделён по слоям: `routes` принимают HTTP-запросы, `services` реализуют бизнес-логику, `models` описывают ORM-сущности, `schemas` задают внешний контракт, `core` содержит инфраструктурные механизмы.

## 4. Frontend

Приложение собирается Vite и поставляется как статический bundle в Nginx. `App.tsx` управляет вкладками, гостевым режимом, выбранной картой и модальными окнами. TanStack Query отвечает за загрузку и инвалидирование данных после мутаций.

`QuickCalcScreen` использует локальный справочник `frontend/src/data/merchants.ts`: выбор магазина автоматически задаёт категорию. Отдельного merchant API нет. В `MyCardsScreen` компонент `InteractivePiggyBank` запускает анимацию рядом со статистикой начисленного кэшбэка.

| Экран/компонент | Основные функции | Доступ |
| --- | --- | --- |
| `LandingScreen` | Вход, регистрация, переход в гостевой режим | Неавторизованный пользователь |
| `QuickCalcScreen` | Поиск магазина по локальным подсказкам, выбор категории и суммы, scope `all`/`my_cards`, top-3 и объяснения | Гость и авторизованный пользователь |
| `MyCardsScreen` | Карты пользователя, категории, использованный месячный лимит и статистика | Авторизованный пользователь |
| `CatalogScreen` | Каталог, поиск, фильтр по банку/категории, добавление в кошелёк | Просмотр доступен гостю; изменение кошелька требует входа |
| `CardDetailModal`, `AuthModal` | Условия карты и формы входа/регистрации | В зависимости от действия |

### API-клиент и режимы

- HTTP-режим включён при любом `VITE_API_MODE`, кроме `mock`; запросы идут на `/api/v1` с `credentials: include`.
- HTTP-ошибки преобразуются в `Error` с кодом, `detail` и `X-Request-ID`, чтобы связывать ошибки UI с логами.
- Mock-режим использует `mockServer`/`mockData` и `localStorage`; backend и база данных не нужны.
- Гостевой режим — состояние frontend, а не отдельная серверная сессия; расчёт выполняется с `scope=all`.

## 5. Backend и API

FastAPI публикует прикладные маршруты под `/api/v1`. Middleware добавляет request ID, структурированный лог, Prometheus-метрики и единый ответ 500 для необработанных исключений. CORS использует настроенные origins, cookie и `X-Request-ID`. Маршруты и схемы ответов описаны в OpenAPI; ошибки документируются общей схемой `ErrorOut`, а cookie-сессия представлена как `CookieAuth`.

| Метод и маршрут | Назначение | Авторизация |
| --- | --- | --- |
| `GET /health` | Проверка приложения и `SELECT 1` в БД; latency и статус | Нет |
| `GET /metrics` | Prometheus exposition format; endpoint доступен внутри Docker-сети backend | Внутренняя сеть |
| `GET /api/v1/categories` | Категории и fallback-категория | Нет |
| `GET /api/v1/cards` | Каталог; фильтры `category_code`, `bank_slug`, `search` | Нет |
| `GET /api/v1/cards/{card_id}` | Карта и правила; `card_id` — id или slug | Нет |
| `POST /api/v1/recommendations` | Расчёт, сортировка, `top_3`, `all_results`, `better_catalog_offer` | `scope=all` — нет; `scope=my_cards` — обязательна |
| `GET/POST/PATCH/DELETE /api/v1/my-cards...` | Личный кошелёк, категории и использованный лимит | Обязательна |
| `GET/POST /api/v1/stats` | Месячная статистика и запись покупки | Обязательна |
| `POST /api/v1/auth/register` | Регистрация и выдача cookie-сессии | Нет |
| `POST /api/v1/auth/login` | Проверка пароля и выдача cookie-сессии | Нет |
| `POST /api/v1/auth/logout` | Отзыв текущей сессии и очистка cookie | Обязательна |
| `GET /api/v1/auth/me` | Текущий аккаунт | Обязательна |
| `DELETE /api/v1/auth/me` | Удаление аккаунта после повторной проверки пароля | Обязательна |

### Гостевая сессия

`POST /api/v1/session` отсутствует: endpoint удалён как неиспользуемый, тест проверяет ответ 404. Сессия создаётся только через регистрацию или вход. Гостевой режим не создаёт пользователя и не сохраняет гостевые данные на backend.

## 6. Расчёт кэшбэка

Основная логика находится в `backend/app/services/calculation.py`. Денежные значения обрабатываются через `Decimal`; результат включает объяснение и детерминированную сортировку.

1. Найти категорию по нормализованному коду; если её нет — вернуть 404.
2. Загрузить активные карты, банки и правила с учётом `valid_from`/`valid_to`.
3. Для карты найти правило категории и fallback `ALL_PURCHASES`.
4. Если правило категории требует ежемесячного выбора, а категория не выбрана для карты пользователя, применить fallback или вернуть объяснение `CATEGORY_NOT_SELECTED`.
5. Проверить `min_purchase_rub`. При невыполнении вернуть нулевой кэшбэк с `MIN_PURCHASE_NOT_MET`.
6. Рассчитать `amount × rate / 100` и округлить вниз до целого рубля (`FLOOR_RUB`).
7. Учесть остаток месячного лимита; возможны `LIMIT_CAPPED` и `LIMIT_EXHAUSTED`.
8. Отсортировать результаты по кэшбэку, принадлежности пользователю, остатку лимита, ставке и slug карты.
9. Для `scope=my_cards` сравнить лучший результат с картами каталога и вернуть `better_catalog_offer`, если каталог выгоднее.

```text
rounded_cashback = FLOOR(amount * rate_percent / 100)
final_cashback = min(rounded_cashback, remaining_limit)

Порядок сортировки:
1. Максимальный cashback
2. Карта пользователя
3. Больший remaining limit
4. Большая ставка
5. card.slug — для детерминизма
```

**Пример:** покупка 2 500 ₽ в категории `SUPERMARKETS` при ставке 7% даёт 175 ₽ до ограничения. При остатке месячного лимита 100 ₽ результат — 100 ₽ с объяснением об остатке лимита. Если отдельное правило не применимо, может использоваться `ALL_PURCHASES`.

## 7. Модель данных

SQLAlchemy-модели находятся в `backend/app/models.py`. В production используется PostgreSQL; SQLite поддерживается для локальной разработки и тестов.

| Сущность | Основные поля | Назначение |
| --- | --- | --- |
| `Bank` | `id`, `slug`, `name`, `accent_color` | Банк; связан с картами |
| `Category` | `code`, `name`, `icon`, `is_fallback` | Справочник категорий; `ALL_PURCHASES` — fallback |
| `Card` | `slug`, `bank_id`, `name`, `apply_url`, flags, `caveats` | Каталог карт; связан с правилами кэшбэка |
| `CashbackRule` | `card_id`, `category_id`, `rate_percent`, лимит, минимум, срок, `rule_hash` | Версионируемые правила; уникальность по карте, категории и `valid_from` |
| `User` | `email`, `password_hash`, `created_at` | Аккаунт-владелец кошелька, покупок и сессий |
| `UserSession` | `user_id`, хэш `token`, `expires_at` | Cookie-сессия; срок жизни по умолчанию 30 дней |
| `UserCard` | `user_id`, `card_id`, `custom_label`, `selected_category_codes` | Карта пользователя; уникальность по `user_id` + `card_id` |
| `UserMonthlyLimit` | `user_card_id`, `period_ym`, `used_cashback_rub` | Использованный лимит по карте и месяцу |
| `PurchaseStat` | `user_id`, `card_id`, категория, сумма, кэшбэк, дата | История покупок и месячная статистика |

### Инициализация и миграции

- `app.init_db` вызывает `Base.metadata.create_all` и выполняет лёгкие аддитивные проверки существующих таблиц/колонок.
- `backend/migrations` содержит SQL-историю `001_initial.sql`, `002_accounts.sql` и `003_user_sessions.sql` для PostgreSQL.
- При миграции старой `user_sessions` без `expires_at` старые строки очищаются, чтобы не сохранять plaintext-сессии.
- `scripts/seed.py` идемпотентно добавляет банки, 10 категорий, 12 карт и актуальные/архивные правила.

## 8. Авторизация и безопасность

- Email нормализуется; пароль проверяется по правилам сложности и хэшируется через `pwdlib` с рекомендуемым Argon2.
- Backend создаёт случайный session token, хранит в БД только SHA-256-хэш и передаёт исходный токен только в `HttpOnly` cookie.
- Cookie использует `SameSite=Lax`, `Path=/`, срок действия 30 дней и флаг `Secure` из `SESSION_COOKIE_SECURE`.
- `current_user` хэширует полученный cookie, находит `UserSession`, проверяет срок действия и возвращает пользователя.
- Logout удаляет текущую сессию и очищает cookie; удаление аккаунта каскадно удаляет пользовательские данные и требует повторного ввода пароля.
- Есть ограничения попыток регистрации/входа; после пяти неудачных входов для пары IP/email включается временная блокировка.
- Nginx задаёт `auth_limit` — 10 запросов в минуту, `api_limit` — 120 запросов в минуту, с burst.
- Security headers: CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`.
- `apply_url` проходит sanitization перед выдачей в API.
- Заголовок `x-session-token` не используется: доступ определяется cookie-сессией.

## 9. Наблюдаемость

### Метрики

- HTTP: количество запросов, latency histogram, запросы в процессе и 5xx по method/handler/status.
- База данных: `cashbacker_db_up`, обновляемый health endpoint.
- Бизнес-метрики: количество расчётов по category/scope/status, распределение сумм покупок, события auth.
- Prometheus опрашивает `backend:8000/metrics` каждые 15 секунд.
- Правила в `monitoring/prometheus/alerts.yml` поднимают `BackendDown` и `DatabaseDown` при сбое дольше минуты, `High5xxRate` при доле 5xx выше 5% и `HighP95Latency` при p95 latency выше 1 секунды.

### Логи и dashboards

- Backend пишет однострочные JSON-логи с `timestamp`, `level`, `logger`, `message`, `request_id` и полями запроса.
- Promtail читает Docker logs и отправляет их в Loki.
- Grafana автоматически получает Prometheus/Loki datasources и dashboard **CashBacker Observability & Diagnostics**.
- Сквозной `X-Request-ID` возвращается клиенту и помогает связать ошибку UI с записью в логе.

`GET /health` проверяет БД через `SELECT 1` и возвращает 200 или 503 с состоянием database.

Swagger UI, ReDoc и `/openapi.json` проксируются через Nginx. Они включены по умолчанию (`ENABLE_DOCS=true`) и отключаются настройкой `ENABLE_DOCS=false`. Экспортированные спецификации хранятся в `docs/openapi.json` и `docs/openapi.yaml`; обновить их можно командой `python backend/scripts/export_openapi.py`.

## 10. Запуск и доставка

### Docker Compose

```bash
cp .env.example .env
# Задать POSTGRES_USER, POSTGRES_PASSWORD и параметры окружения
docker compose up -d --build
```

| Сервис | Образ/порт | Назначение |
| --- | --- | --- |
| `db` | `postgres:16-alpine`, 5432 | Volume `postgres_data`; healthcheck `pg_isready` |
| `backend` | локальный Dockerfile, 8000 | Ждёт healthy DB; запускает `init_db`, `seed` и Uvicorn |
| `frontend` | Node build → `nginx:1.27`, 80 | Публичный вход приложения и reverse proxy |
| `prometheus` | `prom/prometheus:v2.55.1`, внутренний 9090 | Scrape backend, загрузка alert rules; volume `prometheus_data` |
| `loki` / `promtail` | `grafana/loki` и `promtail:3.3.2` | Сбор и хранение Docker logs |
| `grafana` | `grafana/grafana:11.4.0`, 3000 | Volume `grafana_data`; доступ через `/grafana/` |

- Frontend: `http://localhost/`.
- Healthcheck: `http://localhost/health`.
- Grafana: `http://localhost/grafana/`.
- Swagger UI: `http://localhost/docs`; ReDoc: `http://localhost/redoc`; OpenAPI JSON: `http://localhost/openapi.json`.
- В Compose `ENABLE_DOCS=true` по умолчанию; отключить можно через `.env` (`ENABLE_DOCS=false`).
- Версионируемые схемы OpenAPI лежат в `docs/openapi.json` и `docs/openapi.yaml`; генератор — `python backend/scripts/export_openapi.py`.
- В Docker Compose Grafana также привязана к `127.0.0.1:3000`; публичный вход проходит через Nginx.

### CI/CD

- Backend job использует Python 3.12, устанавливает `./backend[dev]` и запускает `pytest -v`.
- Frontend job использует Node 20, выполняет `npm ci` и `npm run build`.
- Deploy job запускается для ветки `app`: по SSH копирует проект в `/opt/cashbacker`, создаёт backup БД перед обновлением (если БД уже запущена), выполняет `docker compose up -d --build --remove-orphans` и проверяет `/health`. При неудаче healthcheck job выводит состояние Compose и последние логи backend/frontend и завершается ошибкой.
- На VM должен быть настроен `.env`; job поддерживает `docker` и `sudo docker`.

### Резервное копирование

`scripts/backup_db.sh` использует `pg_dump` и создаёт gzip-дамп PostgreSQL. Перед структурными изменениями рекомендуется создать backup. Восстановление выполняется через `psql` в контейнере `db`.

## 11. Тестирование

| Набор | Что проверяет |
| --- | --- |
| `test_calculation.py` | Расчёт, лимиты, minimum purchase, fallback, сроки действия правил и детерминированную сортировку |
| `test_api.py` | Контракт frontend/backend: каталог, auth, cookie-сессии, кошелёк, рекомендации, статистика, logout, lockout и удаление аккаунта |
| `test_observability.py` | Request ID, health/metrics и наблюдаемость HTTP-ошибок/логов |
| CI frontend build | TypeScript compile и production Vite build |

Интеграционные тесты также фиксируют отсутствие `POST /api/v1/session` (ожидается 404), запрет поддельного `x-session-token` и отсутствие `session_token` в JSON-ответах auth.

## 12. Ограничения

- Гостевой режим не имеет серверной анонимной сессии: данные гостя не сохраняются между устройствами/сессиями.
- Backend rate limiter хранит состояние в памяти процесса; для нескольких экземпляров нужен общий механизм, например Redis. Nginx-лимиты также завязаны на конкретный reverse proxy.
- Миграционный механизм аддитивный и лёгкий; для сложных изменений схемы рекомендуется полноценный migration tool и формальный порядок отката.
- Seed-данные и правила являются демонстрационным каталогом; автоматической интеграции с банковскими системами и обновления правил из внешнего источника нет.
- Справочник магазинов во frontend статический и лишь подставляет категорию. Он не подтверждает MCC и не гарантирует фактическое начисление: условия банка могут зависеть от MCC, подписки, способа оплаты и партнёрских ограничений.
- Кэшбэк по бонусам/баллам приводится к отображаемой денежной оценке по заданному правилу.
- Grafana защищена собственной авторизацией. Для публичного production-развёртывания необходимы HTTPS/reverse proxy и управление секретами.
- Отдельного frontend-тестового набора нет; UI проверяется сборкой и backend contract/integration tests.

## 13. Развитие

- Вынести rate limiting и lockout в Redis при горизонтальном масштабировании.
- Добавить Alembic или другой формальный механизм миграций с версионированием и rollback-политикой.
- Ввести административный контур для редактирования банков, карт и cashback rules с аудитом изменений.
- Добавить внешнюю загрузку и проверку актуальности банковских условий с сохранением истории версий правил.
- Добавить E2E- или component-тесты frontend для расчёта и авторизации.
- Добавить HTTPS, секрет-хранилище, политики backup retention и алерты Grafana/Prometheus.
- При необходимости реализовать серверную гостевую корзину отдельным контрактом, не возвращая plaintext-токены и не смешивая её с аккаунтами.

## 14. Сквозной сценарий

1. Пользователь открывает SPA через Nginx.
2. React запрашивает категории и карты, затем вызывает `POST /api/v1/recommendations`.
3. Nginx проксирует запрос в FastAPI и применяет ограничения/заголовки.
4. FastAPI валидирует Pydantic payload и получает SQLAlchemy session.
5. `calculation.py` выбирает активное правило, учитывает лимиты и сортирует карты.
6. Сериализатор формирует JSON; middleware добавляет request ID, метрики и structured log.
7. React показывает `top_3`/`all_results` и объяснение результата.
8. При авторизации cookie связывает запрос с `UserSession`; операции wallet/stats выполняются для соответствующего `user_id`.
9. Prometheus и Loki собирают данные backend; Grafana показывает состояние системы.

---

**Источник истины для этой версии:** код ветки `app`, проверенный на commit `cc4beff`. При изменении API, схемы БД, frontend-сценариев, OpenAPI или Compose-конфигурации обновляйте эту документацию.
