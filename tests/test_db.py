import sqlite3
import pytest

from contextlib import closing
from app.db import (
    initialize_database,
    apply_migrations,
    MIGRATION_FILE,
    MIGRATION_FILES,
)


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

def migration_snapshot(db_path):
    with closing(sqlite3.connect(db_path)) as conn:
        schema = conn.execute(
            "PRAGMA table_info(products)"
        ).fetchall()

        products = conn.execute("""
            SELECT * FROM products ORDER BY id
        """).fetchall()

        history = conn.execute("""
            SELECT version, filename, checksum, applied_at
            FROM schema_migrations
            ORDER BY version
        """).fetchall()

    return schema, products, history


def test_v002_fresh_install_equals_upgrade(tmp_path):
    fresh_db = tmp_path / "fresh.sqlite3"
    upgraded_db = tmp_path / "upgraded.sqlite3"

    initialize_database(fresh_db)

    initialize_database(upgraded_db, MIGRATION_FILE)
    initialize_database(upgraded_db)

    fresh_schema, fresh_data, fresh_history = (
        migration_snapshot(fresh_db)
    )

    upgraded_schema, upgraded_data, upgraded_history = (
        migration_snapshot(upgraded_db)
    )

    assert fresh_schema == upgraded_schema
    assert fresh_data == upgraded_data

    assert [row[:3] for row in fresh_history] == [
        row[:3] for row in upgraded_history
    ]


def test_v002_checksum_mismatch(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    initialize_database(db_path)

    before = migration_snapshot(db_path)

    modified = tmp_path / MIGRATION_FILES[1].name

    modified.write_bytes(
        MIGRATION_FILES[1].read_bytes() + b"\n"
    )

    with pytest.raises(RuntimeError, match="checksum"):
        apply_migrations(
            db_path,
            (MIGRATION_FILE, modified)
        )

    assert migration_snapshot(db_path) == before


def test_v002_rollback_on_error(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    initialize_database(db_path, MIGRATION_FILE)

    before = migration_snapshot(db_path)

    broken = tmp_path / MIGRATION_FILES[1].name

    broken.write_bytes(
        MIGRATION_FILES[1].read_bytes()
        + b"\nSELECT invalid_column;\n"
    )

    with pytest.raises(sqlite3.OperationalError):
        apply_migrations(
            db_path,
            (MIGRATION_FILE, broken)
        )

    assert migration_snapshot(db_path) == before


def test_v002_rejects_unknown_products(tmp_path):
    db_path = tmp_path / "test.sqlite3"

    initialize_database(db_path, MIGRATION_FILE)

    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("""
            INSERT INTO products
                (name, description, price_kopecks)
            VALUES (?, ?, ?)
        """, (
            "Unknown product",
            "Migration test",
            10000,
        ))

        conn.commit()

    before = migration_snapshot(db_path)

    with pytest.raises(RuntimeError, match="Unknown product"):
        initialize_database(db_path)

    assert migration_snapshot(db_path) == before


def test_restore_v001_backup(tmp_path):
    db_path = tmp_path / "working.sqlite3"
    backup_path = tmp_path / "backup.sqlite3"
    restored_path = tmp_path / "restored.sqlite3"

    initialize_database(db_path, MIGRATION_FILE)

    before = migration_snapshot(db_path)

    with closing(sqlite3.connect(db_path)) as source:
        with closing(sqlite3.connect(backup_path)) as backup:
            source.backup(backup)

    initialize_database(db_path)

    with closing(sqlite3.connect(backup_path)) as backup:
        with closing(sqlite3.connect(restored_path)) as restored:
            backup.backup(restored)

            assert restored.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

    assert migration_snapshot(restored_path) == before
