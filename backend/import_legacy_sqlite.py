"""Import a pre-account SQLite database into an empty PostgreSQL database.

Usage: DATABASE_URL=postgresql://... python -m backend.import_legacy_sqlite old.db
"""
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import DateTime, func, select, text

from . import main, models  # main creates the destination schema
from .database import engine


TABLES = (
    models.PbGroup, models.Exercise, models.ExercisePbGroup,
    models.Routine, models.RoutineExercise, models.WorkoutSession,
    models.SessionExercise, models.SetLog,
)


def import_database(source_path: str):
    if engine.dialect.name != "postgresql" or not os.getenv("DATABASE_URL"):
        raise SystemExit("Set DATABASE_URL to the destination PostgreSQL database")
    path = Path(source_path).resolve()
    if not path.is_file():
        raise SystemExit(f"SQLite file not found: {path}")
    with sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True) as source:
        source.row_factory = sqlite3.Row
        with engine.begin() as target:
            for model in TABLES:
                if target.scalar(select(func.count()).select_from(model.__table__)):
                    raise SystemExit("Destination must have no workout records before import")
            if target.scalar(select(func.count()).select_from(models.User.__table__)):
                raise SystemExit("Import before creating accounts in the destination")

            counts = {}
            for model in TABLES:
                table = model.__table__
                if not source.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table.name,)).fetchone():
                    counts[table.name] = 0
                    continue
                columns = {row[1] for row in source.execute(f"PRAGMA table_info({table.name})")}
                names = [col.name for col in table.columns if col.name in columns and col.name != "user_id"]
                rows = []
                for source_row in source.execute(f"SELECT {', '.join(names)} FROM {table.name}"):
                    row = {name: source_row[name] for name in names}
                    for column in table.columns:
                        if column.name in row and isinstance(column.type, DateTime) and isinstance(row[column.name], str):
                            row[column.name] = datetime.fromisoformat(row[column.name])
                    rows.append(row)
                if rows:
                    target.execute(table.insert(), rows)
                counts[table.name] = len(rows)

            for model in TABLES:
                table = model.__table__
                if "id" in table.c and table.c.id.primary_key:
                    target.execute(text(
                        f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {table.name}), 1), "
                        f"(SELECT COUNT(*) > 0 FROM {table.name}))"
                    ))
    print(f"Imported legacy records: {counts}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m backend.import_legacy_sqlite old.db")
    import_database(sys.argv[1])
