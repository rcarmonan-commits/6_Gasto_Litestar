"""Fixtures de la API: la aplicación real sobre SQLite con las migraciones de producción."""

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from litestar.testing import TestClient

from app.config.settings import Settings
from app.main import create_app

logging.getLogger("app").setLevel(logging.WARNING)

ADMIN_PASSWORD = "AdminPrueba2026"
DEMO_PASSWORD = "DemoPrueba2026"


# --- Para las pruebas de la API: la app real sobre SQLite con las migraciones -----


def _settings(db: Path) -> Settings:
    return Settings.from_env(
        {
            "APP_ENV": "test",
            "DATABASE_URL": f"sqlite:///{db.as_posix()}",
            "JWT_SECRET": "clave-de-pruebas-con-mas-de-32-bytes-de-largo",
            "ADMIN_USERNAME": "admin",
            "ADMIN_EMAIL": "admin@pruebas.com",
            "ADMIN_PASSWORD": ADMIN_PASSWORD,
            "SEED_DEMO": "true",
            "DEMO_PASSWORD": DEMO_PASSWORD,
            "BCRYPT_ROUNDS": "4",
            "EVENTS_ASYNC": "false",
            "TRM_ENABLED": "false",
        }
    )


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    with TestClient(app=create_app(_settings(tmp_path / "api.db"))) as test_client:
        yield test_client


def login(client: TestClient, usuario: str, password: str) -> dict[str, str]:
    respuesta = client.post("/api/v1/auth/login", json={"usuario": usuario, "password": password})
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['accessToken']}"}


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    return login(client, "admin", ADMIN_PASSWORD)


@pytest.fixture
def maria_headers(client: TestClient) -> dict[str, str]:
    return login(client, "maria.demo", DEMO_PASSWORD)


@pytest.fixture
def revisor_headers(client: TestClient) -> dict[str, str]:
    return login(client, "revisor.demo", DEMO_PASSWORD)
