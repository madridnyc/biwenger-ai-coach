import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.database import Base, get_db
from app.main import app
from app.core.security import hash_password
from app.models.user import User
from app.services.auth import AuthService

# Importamos todos los modelos para que SQLAlchemy registre sus tablas.
from app import models as app_models  # noqa: F401


TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def override_get_db():
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        db = TestingSessionLocal()
        superuser = User(
            username="test_admin",
            email="test-admin@example.com",
            hashed_password=hash_password("TestPassword123!"),
            is_active=True,
            is_superuser=True,
        )
        db.add(superuser)
        db.commit()
        db.refresh(superuser)
        token = AuthService.create_token(superuser)
        db.close()
        test_client.headers.update(
            {"Authorization": f"Bearer {token}"}
        )
        yield test_client


@pytest.fixture
def anonymous_client():
    with TestClient(app) as test_client:
        yield test_client
