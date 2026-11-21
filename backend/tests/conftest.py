import pytest
import os
import uuid
from app.db.session import engine, Base, SessionLocal
from app.db.seed import bootstrap_defaults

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
