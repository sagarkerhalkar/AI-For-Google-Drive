import os
os.environ["DATABASE_URL"] = "sqlite:///./test_ai_drive.db"
os.environ["JWT_SECRET"] = "test-secret-value-that-is-at-least-32-bytes-long"
os.environ["TOKEN_ENCRYPTION_KEY"] = "xO-5B7d1tm-vm39yPe6zbZVh-GY3O1qrCAy4mbwxWnQ="

import pytest
from fastapi.testclient import TestClient
from app.db import Base, engine, SessionLocal
from app.main import app
from app.models import Organization, User
from app.core.security import hash_password

@pytest.fixture(autouse=True)
def database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        org = Organization(name="Test Org", slug="test-org")
        db.add(org)
        db.flush()
        db.add(User(organization_id=org.id, email="admin@example.com", full_name="Admin", password_hash=hash_password("StrongPass123!"), role="super_admin"))
        db.commit()
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client():
    return TestClient(app)
