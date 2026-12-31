from apps.api.app.core.database import SessionLocal, init_db
from apps.api.app.scripts.seed import seed_database

if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        print(seed_database(db))
    finally:
        db.close()
