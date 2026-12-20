import pytest

from app import create_app
from app.db import initialize_database


@pytest.fixture
def catalog_db(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    initialize_database(db_path)

    return db_path


@pytest.fixture
def catalog_client(catalog_db):
    app = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(catalog_db)
    })

    return app.test_client()