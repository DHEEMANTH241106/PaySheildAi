import os
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    database_path = Path("tests") / "api-test-db.sqlite"
    if database_path.exists():
        database_path.unlink()
    test_engine = create_engine(
        "sqlite:///" + database_path.as_posix(),
        connect_args={"check_same_thread": False},
        future=True,
    )
    Base.metadata.create_all(bind=test_engine)
    test_session = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, future=True)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    test_engine.dispose()
    if database_path.exists():
        database_path.unlink()


def register(client, name="Asha"):
    response = client.post("/api/v1/merchant/register", json={
        "user_id": f"user-{name.lower()}",
        "merchant_name": f"{name} Kumar",
        "shop_name": f"{name} Store",
        "email": f"{name.lower()}@example.test",
        "phone_number": "+919876543210",
        "registered_upi_id": f"{name.lower()}@demo.upi",
    })
    assert response.status_code == 201, response.text
    profile = response.json()
    return profile, {"X-Merchant-ID": profile["merchant_id"]}


def create_order(client, headers, amount=50000):
    response = client.post("/api/v1/merchant/orders", headers=headers, json={
        "product_name": "Headphones",
        "amount_paise": amount,
    })
    assert response.status_code == 201, response.text
    return response.json()


def current_test_db():
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    return db, generator
