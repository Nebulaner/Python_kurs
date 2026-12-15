import os

import pytest

from ipfs_node import db as _db


TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:ChgSQL(0201)@localhost:5432/postgres",
)

print("TEST_DB_URL =", TEST_DB_URL)

@pytest.fixture(scope="session")
def pg_engine():
    engine = _db.init_db(TEST_DB_URL)
    yield engine
    _db.dispose_db()


@pytest.fixture(autouse=True)
def clean_tables(pg_engine):
    with pg_engine.begin() as conn:
        conn.exec_driver_sql("TRUNCATE TABLE blocks, manifests")
    yield