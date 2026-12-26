
import hashlib
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

from .config import BASE_DIR


MIGRATION_FILE = (
    BASE_DIR / "migrations" / "V001__initial_schema.sql"
)

MIGRATION_FILES = (
    MIGRATION_FILE,
    BASE_DIR / "migrations" / "V002__add_product_unit.sql",
)

EXPECTED_VERSIONS = ("V001", "V002")

EXPECTED_PRODUCTS = [
    (1, "Цемент М500"),
    (2, "Кирпич"),
    (3, "Песок"),
    (4, "Арматура"),
]

EXPECTED_UNITS = [
    (1, "мешок"),
    (2, "шт."),
    (3, "м³"),
    (4, "м"),
]


def execute_sql(conn, sql):
    statement = ""

    for line in sql.splitlines(keepends=True):
        statement += line

        if sqlite3.complete_statement(statement):
            conn.execute(statement)
            statement = ""

    if statement.strip():
        raise ValueError("Incomplete SQL statement")


def read_products(conn):
    return conn.execute("""
        SELECT id, name, description, price_kopecks
        FROM products
        ORDER BY id
    """).fetchall()


def apply_migrations(database_path, migration_paths=None):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if migration_paths is None:
        migration_paths = MIGRATION_FILES

    migrations = []

    for migration_path in migration_paths:
        migration_path = Path(migration_path)

        version = migration_path.name.split("__", 1)[0]
        raw = migration_path.read_bytes()
        checksum = hashlib.sha256(raw).hexdigest()

        migrations.append((
            version,
            migration_path.name,
            checksum,
            raw.decode("utf-8-sig"),
        ))

    versions = tuple(item[0] for item in migrations)

    if not versions or versions != EXPECTED_VERSIONS[:len(versions)]:
        raise RuntimeError("Unexpected migration sequence")

    expected_history = [
        (version, filename, checksum)
        for version, filename, checksum, sql in migrations
    ]

    applied = []

    with closing(
        sqlite3.connect(path, isolation_level=None)
    ) as conn:

        for index, migration in enumerate(migrations):

            version, filename, checksum, sql = migration

            conn.execute("BEGIN IMMEDIATE")

            try:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        version TEXT PRIMARY KEY NOT NULL,
                        filename TEXT NOT NULL UNIQUE,
                        checksum TEXT NOT NULL,
                        applied_at TEXT NOT NULL
                    )
                """)

                history = conn.execute("""
                    SELECT version, filename, checksum
                    FROM schema_migrations
                    ORDER BY version
                """).fetchall()

                if history != expected_history[:len(history)]:
                    raise RuntimeError(
                        "Unexpected migration history or checksum"
                    )

                if index < len(history):
                    read_products(conn)

                    if version == "V002":
                        conn.execute("""
                            SELECT unit FROM products LIMIT 1
                        """)

                    conn.commit()
                    continue

                if index != len(history):
                    raise RuntimeError("Missing previous migration")

                if version == "V002":
                    before = read_products(conn)

                    identities = [
                        (row[0], row[1])
                        for row in before
                    ]

                    if identities != EXPECTED_PRODUCTS:
                        raise RuntimeError(
                            "Unknown product records before V002"
                        )

                execute_sql(conn, sql)

                if version == "V001":
                    count = conn.execute(
                        "SELECT COUNT(*) FROM products"
                    ).fetchone()[0]

                    if count != 4:
                        raise RuntimeError(
                            "Expected exactly four products"
                        )

                elif version == "V002":
                    after = read_products(conn)

                    if before != after:
                        raise RuntimeError(
                            "Product data changed during V002"
                        )

                    units = conn.execute("""
                        SELECT id, unit
                        FROM products
                        ORDER BY id
                    """).fetchall()

                    if units != EXPECTED_UNITS:
                        raise RuntimeError(
                            "Incorrect or unspecified product units"
                        )

                conn.execute("""
                    INSERT INTO schema_migrations
                        (version, filename, checksum, applied_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    version,
                    filename,
                    checksum,
                    datetime.now(timezone.utc).isoformat(),
                ))

                conn.commit()
                applied.append(version)

            except Exception:
                conn.rollback()
                raise

    return applied


def initialize_database(database_path, migration_path=None):
    if migration_path is not None:
        return bool(
            apply_migrations(database_path, (migration_path,))
        )

    return bool(apply_migrations(database_path))


def get_products(database_path, query=""):
    with closing(sqlite3.connect(database_path)) as conn:
        conn.row_factory = sqlite3.Row

        products = conn.execute("""
            SELECT id, name, description, price_kopecks, unit
            FROM products
            ORDER BY id
        """).fetchall()

    products = [dict(product) for product in products]

    normalized_query = query.strip().casefold()

    if not normalized_query:
        return products

    return [
        product
        for product in products
        if normalized_query in product["name"].casefold()
    ]