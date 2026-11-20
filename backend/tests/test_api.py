from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.db import Base, get_db
from app.main import app
import scripts.seed as seed_mod


def _setup_test_client(tmp_path: Path) -> TestClient:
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
    return TestClient(app)


def test_full_frontend_backend_contract(tmp_path: Path):
    client = _setup_test_client(tmp_path)
    try:
        headers = {"x-session-token": "anon_test_user_1"}

        assert client.get("/health").status_code == 200

        cats = client.get("/api/v1/categories")
        assert cats.status_code == 200
        assert len(cats.json()) == 10

        cards = client.get("/api/v1/cards")
        assert cards.status_code == 200
        assert len(cards.json()) == 12

        filtered = client.get("/api/v1/cards", params={"category_code": "FUEL", "bank_slug": "vtb"})
        assert filtered.status_code == 200
        assert len(filtered.json()) == 1
        vtb_id = filtered.json()[0]["id"]

        detail = client.get(f"/api/v1/cards/{vtb_id}")
        assert detail.status_code == 200
        assert len(detail.json()["rules"]) >= 4

        # Fresh user starts with 0 cards and 0 used limits (no stubs/pre-seeded cards)
        my_cards = client.get("/api/v1/my-cards", headers=headers)
        assert my_cards.status_code == 200
        assert my_cards.json() == []

        empty_recs = client.post(
            "/api/v1/recommendations",
            headers=headers,
            json={"category_code": "SUPERMARKETS", "amount_rub": "2500", "scope": "my_cards"},
        )
        assert empty_recs.status_code == 200
        assert empty_recs.json()["top_3"] == []
        assert empty_recs.json()["better_catalog_offer"] is not None

        # User adds real cards explicitly; initial used_cashback_rub is 0.00 and no categories auto-selected
        for slug in ("apelsinovaya-x5", "tbank-black", "ozon-karta", "raiffeisen-cashback"):
            res = client.post("/api/v1/my-cards", headers=headers, json={"card_id": slug})
            assert res.status_code == 201
        wallet = client.get("/api/v1/my-cards", headers=headers).json()
        assert len(wallet) == 4
        assert all(uc["used_cashback_rub"] == "0.00" for uc in wallet)
        assert all(uc["selected_category_codes"] == [] for uc in wallet)

        # Explicitly select elevated category on T-Bank Black
        tbank_uc = next(uc for uc in wallet if uc["card"]["slug"] == "tbank-black")
        assert client.patch(
            f"/api/v1/my-cards/{tbank_uc['id']}",
            headers=headers,
            json={"selected_category_codes": ["SUPERMARKETS"]},
        ).status_code == 200

        recs = client.post(
            "/api/v1/recommendations",
            headers=headers,
            json={"category_code": "SUPERMARKETS", "amount_rub": "2500", "scope": "my_cards"},
        )
        assert recs.status_code == 200
        rec_data = recs.json()
        assert len(rec_data["top_3"]) == 3
        assert rec_data["top_3"][0]["card_slug"] == "apelsinovaya-x5"
        assert rec_data["top_3"][0]["cashback_rub"] == "175"

        added = client.post("/api/v1/my-cards", headers=headers, json={"card_id": vtb_id})
        assert added.status_code == 201
        assert len(added.json()) == 5

        stats_post = client.post(
            "/api/v1/stats",
            headers=headers,
            json={
                "card_id": vtb_id,
                "category_code": "FUEL",
                "amount_rub": "2000",
                "cashback_rub": "140",
            },
        )
        assert stats_post.status_code == 201
        assert stats_post.json()["purchases_count"] == 1
        assert stats_post.json()["total_cashback_rub"] == "140.00"

        vtb_uc = next(uc for uc in added.json() if uc["card_id"] == vtb_id)
        patched_cats = client.patch(
            f"/api/v1/my-cards/{vtb_uc['id']}",
            headers=headers,
            json={"selected_category_codes": ["FUEL"]},
        )
        assert patched_cats.status_code == 200
        updated_vtb = next(uc for uc in patched_cats.json() if uc["id"] == vtb_uc["id"])
        assert updated_vtb["selected_category_codes"] == ["FUEL"]

        patched_lim = client.patch(
            f"/api/v1/my-cards/{vtb_uc['id']}/limit",
            headers=headers,
            json={"used_cashback_rub": "2950.00"},
        )
        assert patched_lim.status_code == 200

        deleted = client.delete(f"/api/v1/my-cards/{vtb_id}", headers=headers)
        assert deleted.status_code == 200
        assert len(deleted.json()) == 4

        # Auth flow: registering a new account ALWAYS starts clean (0 cards, 0 used limits)
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

        reg = client.post(
            "/api/v1/auth/register",
            headers=headers,
            json={"email": "User@Example.com", "password": "secret123"},
        )
        assert reg.status_code == 201
        assert reg.json()["email"] == "user@example.com"
        reg_token = reg.json()["session_token"]
        assert reg_token

        me_auth = client.get("/api/v1/auth/me", headers={"x-session-token": reg_token})
        assert me_auth.status_code == 200
        assert me_auth.json()["email"] == "user@example.com"
        assert client.get("/api/v1/my-cards", headers={"x-session-token": reg_token}).json() == []

        # User adds 4 cards to their newly registered account
        for slug in ("apelsinovaya-x5", "tbank-black", "ozon-karta", "raiffeisen-cashback"):
            assert client.post(
                "/api/v1/my-cards",
                headers={"x-session-token": reg_token},
                json={"card_id": slug},
            ).status_code == 201
        assert len(client.get("/api/v1/my-cards", headers={"x-session-token": reg_token}).json()) == 4

        dup = client.post(
            "/api/v1/auth/register",
            json={"email": "user@example.com", "password": "secret123"},
        )
        assert dup.status_code == 409

        assert client.post("/api/v1/auth/logout", headers={"x-session-token": reg_token}).status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 401

        assert client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "wrong"},
        ).status_code == 401

        good_login = client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "secret123"},
        )
        assert good_login.status_code == 200
        assert good_login.json()["session_token"]
        assert len(client.get("/api/v1/my-cards").json()) == 4

        # Multi-device sync: second device opens site (starts empty) and logs into same account
        device2 = TestClient(app)
        d2_headers = {"x-session-token": "anon_device_2"}
        assert device2.get("/api/v1/my-cards", headers=d2_headers).json() == []

        # Device 1 deletes one card (leaving 3 cards)
        first_card_id = client.get("/api/v1/my-cards").json()[0]["card_id"]
        assert client.delete(f"/api/v1/my-cards/{first_card_id}").status_code == 200
        assert len(client.get("/api/v1/my-cards").json()) == 3

        # Device 2 logs in -> gets 3 cards AND Device 1 stays logged in!
        d2_login = device2.post(
            "/api/v1/auth/login",
            headers=d2_headers,
            json={"email": "user@example.com", "password": "secret123"},
        )
        assert d2_login.status_code == 200
        d2_token = d2_login.json()["session_token"]
        assert len(device2.get("/api/v1/my-cards", headers={"x-session-token": d2_token}).json()) == 3
        assert client.get("/api/v1/auth/me").status_code == 200
        assert len(client.get("/api/v1/my-cards").json()) == 3

        # Logging out Device 2 must NOT log out Device 1
        assert device2.post("/api/v1/auth/logout", headers={"x-session-token": d2_token}).status_code == 204
        assert device2.get("/api/v1/auth/me", headers={"x-session-token": d2_token}).status_code == 401
        assert client.get("/api/v1/auth/me").status_code == 200

        # Account deletion removes user, cards, stats, and all sessions
        assert client.delete("/api/v1/auth/me").status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 401
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "secret123"},
        ).status_code == 401
    finally:
        app.dependency_overrides.clear()
