import pytest

from shared.database.database_url import get_database_url


def test_get_database_url_when_set_returns_value(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5433/microservices")

    assert get_database_url() == "postgresql+asyncpg://user:password@localhost:5433/microservices"


def test_get_database_url_when_missing_raises_clear_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        get_database_url()


def test_get_database_url_when_empty_raises_clear_error(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        get_database_url()
