from app.config import Config
from app.db import initialize_database


def main():
    applied = initialize_database(Config.DATABASE_PATH)

    if applied:
        print("V001 migration applied successfully.")
    else:
        print("V001 already applied. No changes made.")

    print(f"Database: {Config.DATABASE_PATH}")


if __name__ == "__main__":
    main()