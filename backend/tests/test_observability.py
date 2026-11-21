import json
import logging
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import scripts.seed as seed_mod
from app.core.db import Base, get_db
from app.core.observability import JsonFormatter, request_id_ctx
from app.core.rate_limit import rate_limiter
from app.main import app


def _setup_client(tmp_path: Path):
    db_file = tmp_path / "obs_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)

    orig_session_local = seed_mod.SessionLocal
    seed_mod.SessionLocal = TestingSessionLocal
    try:
        seed_mod.seed()
    finally:
        seed_mod.SessionLocal = orig_session_local

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    rate_limiter.clear()
    return TestClient(app, base_url="https://testserver")


def test_health_checks_database_and_handles_failure(tmp_path: Path):
    client = _setup_client(tmp_path)
    try:
        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["checks"]["database"]["status"] == "ok"
        assert isinstance(body["checks"]["database"]["latency_ms"], float)
        assert "X-Request-ID" in res.headers

        def broken_db():
            class BrokenSession:
                def execute(self, *_args, **_kwargs):
                    raise RuntimeError("db offline")

            yield BrokenSession()

        app.dependency_overrides[get_db] = broken_db
        degraded = client.get("/health")
        assert degraded.status_code == 503
        assert degraded.json()["status"] == "degraded"
        assert degraded.json()["checks"]["database"]["status"] == "error"
    finally:
        app.dependency_overrides.clear()


def test_request_id_propagation_and_prometheus_metrics(tmp_path: Path):
    client = _setup_client(tmp_path)
    try:
        # Valid custom X-Request-ID is preserved; invalid characters are replaced.
        custom_id = "demo-trace-123"
        cats = client.get("/api/v1/categories", headers={"X-Request-ID": custom_id})
        assert cats.status_code == 200
        assert cats.headers["X-Request-ID"] == custom_id

        unsafe = client.get("/api/v1/categories", headers={"X-Request-ID": "bad\nheader value!"})
        assert unsafe.status_code == 200
        assert unsafe.headers["X-Request-ID"] != "bad\nheader value!"
        assert len(unsafe.headers["X-Request-ID"]) == 32

        rec = client.post(
            "/api/v1/recommendations",
            json={"category_code": "SUPERMARKETS", "amount_rub": 2500, "scope": "all"},
        )
        assert rec.status_code == 200

        # Invalid category and unauthorized requests must not leak raw input into Prometheus labels.
        bad_cat = client.post(
            "/api/v1/recommendations",
            json={"category_code": "ARBITRARY_USER_INPUT_404", "amount_rub": 1000, "scope": "all"},
        )
        assert bad_cat.status_code == 404

        unauth = client.post(
            "/api/v1/recommendations",
            json={"category_code": "ARBITRARY_USER_INPUT_401", "amount_rub": 1000, "scope": "my_cards"},
        )
        assert unauth.status_code == 401

        metrics_res = client.get("/metrics")
        assert metrics_res.status_code == 200
        text = metrics_res.text
        assert "http_requests_total" in text
        assert "http_request_duration_seconds_bucket" in text
        assert "cashbacker_db_up" in text
        assert 'cashbacker_recommendations_total{category="SUPERMARKETS",scope="all",status="ok"}' in text
        assert 'cashbacker_recommendations_total{category="UNKNOWN",scope="all",status="not_found"}' in text
        assert 'cashbacker_recommendations_total{category="UNKNOWN",scope="my_cards",status="unauthorized"}' in text
        assert "ARBITRARY_USER_INPUT_404" not in text
        assert "ARBITRARY_USER_INPUT_401" not in text
    finally:
        app.dependency_overrides.clear()


def test_json_formatter_outputs_structured_json_with_request_id():
    formatter = JsonFormatter()
    token = request_id_ctx.set("req-abc-99")
    try:
        record = logging.LogRecord(
            name="cashbacker.http",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="http_request",
            args=(),
            exc_info=None,
        )
        record.method = "POST"
        record.path = "/api/v1/recommendations"
        record.status_code = 200
        record.duration_ms = 12.4
        parsed = json.loads(formatter.format(record))
        assert parsed["request_id"] == "req-abc-99"
        assert parsed["level"] == "INFO"
        assert parsed["method"] == "POST"
        assert parsed["status_code"] == 200
        assert parsed["duration_ms"] == 12.4
    finally:
        request_id_ctx.reset(token)
