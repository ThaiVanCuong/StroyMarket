import sqlite3
import pytest

from contextlib import closing
from app.db import initialize_database, MIGRATION_FILE


def test_initial_migration(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    assert initialize_database(db_path) is True

    with closing(sqlite3.connect(db_path)) as conn:
        products = conn.execute("""
            SELECT id, name, price_kopecks
            FROM products
            ORDER BY id
        """).fetchall()

        assert products == [
            (1, "Цемент М500", 55000),
            (2, "Кирпич", 2500),
            (3, "Песок", 120000),
            (4, "Арматура", 18000)
        ]

        versions = conn.execute("""
            SELECT version FROM schema_migrations
            ORDER BY version
        """).fetchall()

        assert versions == [("V001",), ("V002",)]


def test_repeated_migration(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    assert initialize_database(db_path) is True
    assert initialize_database(db_path) is False

    with closing(sqlite3.connect(db_path)) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        history_count = conn.execute(
            "SELECT COUNT(*) FROM schema_migrations"
        ).fetchone()[0]

    assert count == 4
    assert history_count == 2


def test_price_integer(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    initialize_database(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        types = conn.execute("""
            SELECT DISTINCT typeof(price_kopecks)
            FROM products
        """).fetchall()

        assert types == [("integer",)]

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO products
                (name, description, price_kopecks)
                VALUES ('Test', 'Test', 10.5)
            """)


def test_migration_checksum(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    migration = tmp_path / MIGRATION_FILE.name

    migration.write_bytes(MIGRATION_FILE.read_bytes())

    initialize_database(db_path, migration)

    migration.write_bytes(
        migration.read_bytes() + b"\n"
    )

    with pytest.raises(RuntimeError):
        initialize_database(db_path, migration)


def test_migration_rollback(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    migration = tmp_path / MIGRATION_FILE.name

    migration.write_bytes(
        MIGRATION_FILE.read_bytes()
        + b"\nSELECT invalid_column;\n"
    )

    with pytest.raises(sqlite3.OperationalError):
        initialize_database(db_path, migration)

    with closing(sqlite3.connect(db_path)) as conn:
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

    assert tables == []


def test_v002_preserves_existing_data(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    assert initialize_database(db_path, MIGRATION_FILE) is True

    query = """
        SELECT id, name, description, price_kopecks
        FROM products
        ORDER BY id
    """

    with closing(sqlite3.connect(db_path)) as conn:
        before = conn.execute(query).fetchall()

    assert initialize_database(db_path) is True

    with closing(sqlite3.connect(db_path)) as conn:
        after = conn.execute(query).fetchall()

        units = conn.execute("""
            SELECT id, unit
            FROM products
            ORDER BY id
        """).fetchall()

        versions = conn.execute("""
            SELECT version
            FROM schema_migrations
            ORDER BY version
        """).fetchall()

    assert before == after

    assert units == [
        (1, "мешок"),
        (2, "шт."),
        (3, "м³"),
        (4, "м"),
    ]

    assert versions == [("V001",), ("V002",)]

    assert initialize_database(db_path) is False
