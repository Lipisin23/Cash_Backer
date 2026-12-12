import json
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.db import Base, get_db
from app.core.rate_limit import rate_limiter
from app.main import app
from app.models import UserSession, utc_now
import scripts.seed as seed_mod


def _setup_test_client(tmp_path: Path):
    db_file = tmp_path / "test_cashbacker.db"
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
    return TestClient(app, base_url="https://testserver"), TestingSessionLocal


def test_full_frontend_backend_contract(tmp_path: Path):
    client, SessionLocal = _setup_test_client(tmp_path)
    try:
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 200
        assert client.get("/openapi.json").status_code == 200

        cats = client.get("/api/v1/categories")
        assert cats.status_code == 200
        assert len(cats.json()) == 10

        cards = client.get("/api/v1/cards")
        assert cards.status_code == 200
        assert len(cards.json()) == 12

        # LIKE wildcards must be escaped rather than matching all cards
        wildcard = client.get("/api/v1/cards", params={"search": "%%%"})
        assert wildcard.status_code == 200
        assert wildcard.json() == []

        filtered = client.get("/api/v1/cards", params={"category_code": "FUEL", "bank_slug": "vtb"})
        assert filtered.status_code == 200
        assert len(filtered.json()) == 1
        vtb_id = filtered.json()[0]["id"]

        detail = client.get(f"/api/v1/cards/{vtb_id}")
        assert detail.status_code == 200
        assert len(detail.json()["rules"]) >= 4

        # Unused anonymous session endpoint must be removed, and client-supplied tokens rejected
        assert client.post("/api/v1/session").status_code == 404
        assert client.get("/api/v1/my-cards", headers={"x-session-token": "forged_client_token"}).status_code == 401
        assert client.get("/api/v1/my-cards").status_code == 401

        # Weak email / weak password rejected cleanly
        assert client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "secret123"},
        ).status_code == 422
        assert client.post(
            "/api/v1/auth/register",
            json={"email": "user@example.com", "password": "password123"},
        ).status_code == 422

        # Fresh user starts with 0 cards and 0 used limits; session_token is never returned in JSON
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "User@Example.com", "password": "StrongPass123!"},
        )
        assert reg.status_code == 201
        assert reg.json()["email"] == "user@example.com"
        assert "session_token" not in reg.json()
        assert "session_token" in client.cookies
        raw_cookie_token = client.cookies["session_token"]

        # DB must store hashed token + expires_at, never raw cookie token
        with SessionLocal() as db:
            sess = db.scalar(select(UserSession))
            assert sess is not None
            assert sess.token != raw_cookie_token
            assert sess.expires_at > utc_now()

        me_auth = client.get("/api/v1/auth/me")
        assert me_auth.status_code == 200
        assert client.get("/api/v1/my-cards").json() == []

        # Empty recs initially
        empty_recs = client.post(
            "/api/v1/recommendations",
            json={"category_code": "SUPERMARKETS", "amount_rub": "2500", "scope": "my_cards"},
        )
        assert empty_recs.status_code == 200
        assert empty_recs.json()["top_3"] == []
        assert empty_recs.json()["better_catalog_offer"] is not None

        # User adds cards explicitly
        for slug in ("apelsinovaya-x5", "tbank-black", "ozon-karta", "raiffeisen-cashback"):
            assert client.post("/api/v1/my-cards", json={"card_id": slug}).status_code == 201
        wallet = client.get("/api/v1/my-cards").json()
        assert len(wallet) == 4
        assert all(uc["used_cashback_rub"] == "0.00" for uc in wallet)
        assert all(uc["selected_category_codes"] == [] for uc in wallet)

        # Server rejects exceeding max_selected_categories or unknown category codes
        tbank_uc = next(uc for uc in wallet if uc["card"]["slug"] == "tbank-black")
        assert client.patch(
            f"/api/v1/my-cards/{tbank_uc['id']}",
            json={"selected_category_codes": ["NON_EXISTENT"]},
        ).status_code == 422
        too_many = ["SUPERMARKETS", "CAFE", "TAXI", "FUEL", "PHARMACY", "ELECTRONICS", "TRAVEL", "CLOTHING"]
        assert client.patch(
            f"/api/v1/my-cards/{tbank_uc['id']}",
            json={"selected_category_codes": too_many},
        ).status_code == 422

        assert client.patch(
            f"/api/v1/my-cards/{tbank_uc['id']}",
            json={"selected_category_codes": ["SUPERMARKETS"]},
        ).status_code == 200

        recs = client.post(
            "/api/v1/recommendations",
            json={"category_code": "SUPERMARKETS", "amount_rub": "2500", "scope": "my_cards"},
        )
        assert recs.status_code == 200
        assert recs.json()["top_3"][0]["card_slug"] == "apelsinovaya-x5"
        assert recs.json()["top_3"][0]["cashback_rub"] == "175"

        added = client.post("/api/v1/my-cards", json={"card_id": vtb_id})
        assert added.status_code == 201
        vtb_uc = next(uc for uc in added.json() if uc["card_id"] == vtb_id)
        assert client.patch(
            f"/api/v1/my-cards/{vtb_uc['id']}",
            json={"selected_category_codes": ["FUEL"]},
        ).status_code == 200

        # Server rejects unknown category_code and overwrites forged client cashback_rub
        assert client.post(
            "/api/v1/stats",
            json={"card_id": vtb_id, "category_code": "FAKE_CAT", "amount_rub": "2000", "cashback_rub": "9999"},
        ).status_code == 422

        stats_post = client.post(
            "/api/v1/stats",
            json={
                "card_id": vtb_id,
                "category_code": "FUEL",
                "amount_rub": "2000",
                "cashback_rub": "99999",
            },
        )
        assert stats_post.status_code == 201
        assert stats_post.json()["purchases_count"] == 1
        assert stats_post.json()["total_cashback_rub"] == "140.00"

        # Logout revokes current HttpOnly cookie session
        assert client.post("/api/v1/auth/logout").status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 401

        # Brute-force lockout after 5 wrong login attempts
        for _ in range(5):
            assert client.post(
                "/api/v1/auth/login",
                json={"email": "user@example.com", "password": "wrongpassword"},
            ).status_code == 401
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "StrongPass123!"},
        ).status_code == 429

        rate_limiter.clear()
        good_login = client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "StrongPass123!"},
        )
        assert good_login.status_code == 200
        assert "session_token" not in good_login.json()

        # Multi-device sync via separate cookie jar
        device2 = TestClient(app, base_url="https://testserver")
        assert device2.get("/api/v1/auth/me").status_code == 401
        assert device2.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "StrongPass123!"},
        ).status_code == 200
        assert len(device2.get("/api/v1/my-cards").json()) == 5
        assert device2.post("/api/v1/auth/logout").status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 200

        # Expired session is rejected and cleaned up
        with SessionLocal() as db:
            for row in db.scalars(select(UserSession)).all():
                row.expires_at = utc_now() - timedelta(minutes=1)
            db.commit()
        assert client.get("/api/v1/auth/me").status_code == 401

        # Log back in, test account deletion requires valid password
        rate_limiter.clear()
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "StrongPass123!"},
        ).status_code == 200

        assert client.request(
            "DELETE",
            "/api/v1/auth/me",
            json={"password": "wrongpassword"},
        ).status_code == 401
        assert client.get("/api/v1/auth/me").status_code == 200

        assert client.request(
            "DELETE",
            "/api/v1/auth/me",
            json={"password": "StrongPass123!"},
        ).status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 401
    finally:
        rate_limiter.clear()
        app.dependency_overrides.clear()


def test_swagger_ui_and_openapi_contract(tmp_path: Path):
    client, _ = _setup_test_client(tmp_path)
    try:
        docs_res = client.get("/docs")
        assert docs_res.status_code == 200
        assert "SwaggerUIBundle" in docs_res.text

        redoc_res = client.get("/redoc")
        assert redoc_res.status_code == 200
        assert "redoc" in redoc_res.text.lower()

        spec_res = client.get("/openapi.json")
        assert spec_res.status_code == 200
        spec = spec_res.json()

        assert spec["info"]["title"] == "CashBacker («Советник») API"
        assert "CookieAuth" in spec["components"]["securitySchemes"]
        assert spec["components"]["securitySchemes"]["CookieAuth"]["in"] == "cookie"
        assert spec["components"]["securitySchemes"]["CookieAuth"]["name"] == "session_token"

        expected_paths = {
            "/health",
            "/api/v1/auth/register",
            "/api/v1/auth/login",
            "/api/v1/auth/logout",
            "/api/v1/auth/me",
            "/api/v1/categories",
            "/api/v1/cards",
            "/api/v1/cards/{card_id}",
            "/api/v1/recommendations",
            "/api/v1/my-cards",
            "/api/v1/my-cards/{item_id}",
            "/api/v1/my-cards/{user_card_id}",
            "/api/v1/my-cards/{user_card_id}/limit",
            "/api/v1/stats",
        }
        assert expected_paths.issubset(spec["paths"].keys())
        assert spec["paths"]["/api/v1/my-cards"]["get"]["security"] == [{"CookieAuth": []}]
        assert spec["paths"]["/api/v1/recommendations"]["post"]["security"] == [
            {"CookieAuth": []},
            {},
        ]

        exported_json = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
        assert exported_json.exists()
        assert json.loads(exported_json.read_text(encoding="utf-8")) == spec
    finally:
        rate_limiter.clear()
        app.dependency_overrides.clear()
