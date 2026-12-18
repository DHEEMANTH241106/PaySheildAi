import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database.tables
import merchant_protection.models
from api.communication import analysis_engine
from database.connection import Base, get_db
from main import app


@pytest.fixture
def api_context(tmp_path):
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'api-test.sqlite'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    test_session = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    previous_session_factory = analysis_engine.intelligence_adapter.session_factory
    analysis_engine.intelligence_adapter.session_factory = test_session
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client, test_session
    finally:
        app.dependency_overrides.clear()
        analysis_engine.intelligence_adapter.session_factory = previous_session_factory
        test_engine.dispose()
