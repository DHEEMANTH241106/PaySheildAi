"""Initialize missing database tables without removing existing data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, engine  # noqa: E402
from app import models  # noqa: E402,F401


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Database tables are initialized; existing data was not deleted.")
