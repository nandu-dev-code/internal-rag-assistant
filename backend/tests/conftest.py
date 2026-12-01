import os
import pytest

# Isolate test suite from the local development database (app_local.db)
os.environ["DATABASE_URL"] = "sqlite:///./test_suite.db"

from app.core.config import settings
from app.db.session import engine, Base
from app.db.seed import bootstrap_defaults

@pytest.fixture(autouse=True)
def force_mock_ai_provider():
    prev_provider = settings.AI_PROVIDER
    settings.AI_PROVIDER = "mock"
    yield
    settings.AI_PROVIDER = prev_provider

@pytest.fixture(autouse=True)
def clean_db():
    # Before test: reset and reseed
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    bootstrap_defaults()
    yield
    # After test: reset
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    bootstrap_defaults()
