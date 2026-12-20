import hashlib
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

from .config import BASE_DIR


MIGRATION_FILE = (
    BASE_DIR
    / "migrations"
    / "V001__initial_schema.sql"
)


def execute_sql(conn, sql):
    statement = ""

    for line in sql.splitlines(keepends=True):
        statement += line

        if sqlite3.complete_statement(statement):
            conn.execute(statement)
            statement = ""

    if statement.strip():
        raise ValueError("Incomplete SQL statement")


def initialize_database(
    database_path,
    migration_path=MIGRATION_FILE
):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    migration_path = Path(migration_path)

    raw = migration_path.read_bytes()
    checksum = hashlib.sha256(raw).hexdigest()

    with closing(
        sqlite3.connect(path, isolation_level=None)
    ) as conn:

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
            """).fetchall()

            if history:
                expected = [
                    ("V001", migration_path.name, checksum)
                ]

                if history != expected:
                    raise RuntimeError(
                        "Unexpected migration history or checksum"
                    )

                conn.execute("""
                    SELECT id, name, description, price_kopecks
                    FROM products
                    LIMIT 1
                """)

                conn.commit()
                return False

            execute_sql(conn, raw.decode("utf-8-sig"))

            count = conn.execute(
                "SELECT COUNT(*) FROM products"
            ).fetchone()[0]

            if count != 4:
                raise RuntimeError(
                    "Expected exactly four products"
                )

            conn.execute(
                """
                INSERT INTO schema_migrations
                (version, filename, checksum, applied_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    "V001",
                    migration_path.name,
                    checksum,
                    datetime.now(timezone.utc).isoformat()
                )
            )

            conn.commit()
            return True

        except Exception:
            conn.rollback()
            raise
def get_products(database_path):
    with closing(sqlite3.connect(database_path)) as conn:
        conn.row_factory = sqlite3.Row

        products = conn.execute("""
            SELECT id, name, description, price_kopecks
            FROM products
            ORDER BY id
        """).fetchall()

        return [dict(product) for product in products]