"""FastAPI dependency: ClickHouse client."""

from clickhouse_connect.driver.client import Client

from app.db import get_client


def get_db() -> Client:
    return get_client()
