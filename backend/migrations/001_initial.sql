-- Canonical PostgreSQL schema. The application can bootstrap the same schema with
-- `python -m app.init_db`; this file is kept for DB migration tooling.
CREATE TABLE IF NOT EXISTS banks (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(80) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    accent_color VARCHAR(20) NOT NULL DEFAULT '#64748b'
);
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    code VARCHAR(80) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    icon VARCHAR(60) NOT NULL DEFAULT 'sparkles',
    is_fallback BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS cards (
    id SERIAL PRIMARY KEY,
    bank_id INTEGER NOT NULL REFERENCES banks(id),
    slug VARCHAR(120) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    apply_url VARCHAR(500),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    requires_category_selection BOOLEAN NOT NULL DEFAULT FALSE,
    max_selected_categories INTEGER NOT NULL DEFAULT 0,
    reward_label VARCHAR(120) NOT NULL DEFAULT 'Рубли',
    is_cash_rub BOOLEAN NOT NULL DEFAULT TRUE,
    highlights TEXT NOT NULL DEFAULT '',
    caveats JSONB NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS cashback_rules (
    id SERIAL PRIMARY KEY,
    card_id INTEGER NOT NULL REFERENCES cards(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    rate_percent NUMERIC(7,3) NOT NULL,
    monthly_limit_rub NUMERIC(12,2),
    min_purchase_rub NUMERIC(12,2) NOT NULL DEFAULT 0,
    rounding_mode VARCHAR(30) NOT NULL DEFAULT 'FLOOR_RUB',
    valid_from DATE NOT NULL,
    valid_to DATE,
    requires_monthly_selection BOOLEAN NOT NULL DEFAULT FALSE,
    rule_hash VARCHAR(64) UNIQUE NOT NULL,
    UNIQUE(card_id, category_id, valid_from)
);
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(320) UNIQUE,
    password_hash VARCHAR(255),
    session_token VARCHAR(128) UNIQUE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS user_cards (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    card_id INTEGER NOT NULL REFERENCES cards(id),
    custom_label VARCHAR(200),
    selected_category_codes JSONB NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS user_monthly_limits (
    id SERIAL PRIMARY KEY,
    user_card_id INTEGER NOT NULL REFERENCES user_cards(id) ON DELETE CASCADE,
    period_ym VARCHAR(7) NOT NULL,
    used_cashback_rub NUMERIC(12,2) NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS purchase_stats (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    card_id INTEGER NOT NULL REFERENCES cards(id),
    category_code VARCHAR(80) NOT NULL,
    amount_rub NUMERIC(12,2) NOT NULL,
    cashback_rub NUMERIC(12,2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);
