from app.config import Config
from app.db import apply_migrations


def main():
    applied = apply_migrations(Config.DATABASE_PATH)

    if applied:
        for version in applied:
            print(f"{version} migration applied successfully.")
    else:
        print("Database is up to date. No changes made.")

    print(f"Database: {Config.DATABASE_PATH}")


if __name__ == "__main__":
    main()