from functools import lru_cache

import clickhouse_connect
from clickhouse_connect.driver.client import Client

from app.settings import get_settings


@lru_cache(maxsize=1)
def get_client() -> Client:
    s = get_settings()
    return clickhouse_connect.get_client(
        host=s.clickhouse_host,
        port=s.clickhouse_port,
        database=s.clickhouse_db,
        username=s.clickhouse_user,
        password=s.clickhouse_password,
    )
