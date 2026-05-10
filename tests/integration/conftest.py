"""Fixtures for PostgreSQL-backed integration tests."""

import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

_DEFAULT_INTEGRATION_DB = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/wine_ml_test"


def _integration_database_url() -> str:
    url = os.environ.get("INTEGRATION_DATABASE_URL", _DEFAULT_INTEGRATION_DB)
    path = urlparse(url).path.lstrip("/")
    db_name = unquote(path.split("?", 1)[0])
    if db_name == "wine_ml" and os.environ.get("PYTEST_ALLOW_TRUNCATE_WINE_ML") != "1":
        pytest.fail(
            "integration tests TRUNCATE user tables: use database ``wine_ml_test`` "
            "(see INTEGRATION_DATABASE_URL in .env.example), not ``wine_ml``. "
            "To force (destructive), set PYTEST_ALLOW_TRUNCATE_WINE_ML=1."
        )
    return url


@pytest.fixture(scope="session")
def pg_engine():
    url = _integration_database_url()
    try:
        eng = create_engine(url, pool_pre_ping=True)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return eng
    except Exception as exc:
        pytest.skip(f"PostgreSQL недоступна ({url}): {exc}")


@pytest.fixture(scope="session", autouse=True)
def _ensure_integration_schema_migrated(pg_engine):
    repo_root = Path(__file__).resolve().parents[2]
    url = _integration_database_url()
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=repo_root,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        pytest.fail(
            "alembic upgrade head не прошёл для интеграционной БД.\n"
            f"URL: {url}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}\n"
            "Если БД нет: CREATE DATABASE wine_ml_test; (см. .env.example)"
        )


@pytest.fixture(scope="session", autouse=True)
def _bind_app_to_integration_db(pg_engine, _ensure_integration_schema_migrated):
    import app.db.session as db_session

    url = _integration_database_url()
    db_session.engine.dispose()
    db_session.engine = create_engine(url, pool_pre_ping=True)
    db_session.SessionLocal = sessionmaker(
        bind=db_session.engine,
        autocommit=False,
        autoflush=False,
        class_=Session,
    )
    yield
    db_session.engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def _celery_sync_mode(pg_engine, _bind_app_to_integration_db):
    from workers.celery_app import celery_app

    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
    yield
    celery_app.conf.task_always_eager = False


@pytest.fixture(autouse=True)
def _truncate_user_tables(pg_engine):
    stmt = text(
        "TRUNCATE transactions, prediction_jobs, user_monthly_prediction_stats, "
        "user_loyalty_states, wallets, users RESTART IDENTITY CASCADE"
    )
    with pg_engine.begin() as conn:
        conn.execute(stmt)
    yield
    with pg_engine.begin() as conn:
        conn.execute(stmt)


@pytest.fixture
def client(pg_engine):
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
