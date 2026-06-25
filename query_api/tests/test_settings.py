import pytest
from app.settings import Settings


def test_defaults() -> None:
    s = Settings()
    assert s.clickhouse_host == "localhost"
    assert s.clickhouse_port == 8123
    assert s.clickhouse_db == "llm_obs"
    assert s.clickhouse_user == "default"
    assert s.clickhouse_password == ""


def test_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLICKHOUSE_HOST", "ch-host")
    monkeypatch.setenv("CLICKHOUSE_PORT", "9001")
    monkeypatch.setenv("CLICKHOUSE_DB", "custom_db")
    s = Settings()
    assert s.clickhouse_host == "ch-host"
    assert s.clickhouse_port == 9001
    assert s.clickhouse_db == "custom_db"
