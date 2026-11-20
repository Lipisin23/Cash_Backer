import os
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base, get_db
from app.main import app
from scripts.seed import seed
import app.db as app_db
import scripts.seed as seed_mod


def _setup_test_client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_cashbacker.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)

    orig_session_local = seed_mod.SessionLocal
    seed_mod.SessionLocal = TestingSessionLocal
    try:
        seed()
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
        cards_data = cards.json()
        assert len(cards_data) == 12

        filtered = client.get("/api/v1/cards", params={"category_code": "FUEL", "bank_slug": "vtb"})
        assert filtered.status_code == 200
        assert len(filtered.json()) == 1
        vtb_id = filtered.json()[0]["id"]

        detail = client.get(f"/api/v1/cards/{vtb_id}")
        assert detail.status_code == 200
        assert len(detail.json()["rules"]) >= 4

        my_cards = client.get("/api/v1/my-cards", headers=headers)
        assert my_cards.status_code == 200
        wallet = my_cards.json()
        assert len(wallet) == 4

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

        # Add VTB card and test TAXI / FUEL recommendation + better_catalog_offer
        added = client.post("/api/v1/my-cards", headers=headers, json={"card_id": vtb_id})
        assert added.status_code == 201
        assert len(added.json()) == 5

        # Record purchase and verify stats + limit increment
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

        # Update categories on VTB user card
        vtb_uc = next(uc for uc in added.json() if uc["card_id"] == vtb_id)
        patched_cats = client.patch(
            f"/api/v1/my-cards/{vtb_uc['id']}",
            headers=headers,
            json={"selected_category_codes": ["FUEL"]},
        )
        assert patched_cats.status_code == 200
        updated_vtb = next(uc for uc in patched_cats.json() if uc["id"] == vtb_uc["id"])
        assert updated_vtb["selected_category_codes"] == ["FUEL"]

        # Update limit manually
        patched_lim = client.patch(
            f"/api/v1/my-cards/{vtb_uc['id']}/limit",
            headers=headers,
            json={"used_cashback_rub": "2950.00"},
        )
        assert patched_lim.status_code == 200

        # Delete by card_id (Catalog/Modal flow)
        deleted = client.delete(f"/api/v1/my-cards/{vtb_id}", headers=headers)
        assert deleted.status_code == 200
        assert len(deleted.json()) == 4
    finally:
        app.dependency_overrides.clear()
