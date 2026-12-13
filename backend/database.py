"""Configuración de Base de Datos + SQLAlchemy + sesión de FastAPI."""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import with_loader_criteria, Session
from sqlalchemy.orm import declarative_base, sessionmaker

raw_url = os.getenv("DATABASE_URL")

if raw_url:
    # Soporte para Render / Neon / Supabase URLs que usan 'postgres://' (SQLAlchemy 2.0 requiere 'postgresql://')
    if raw_url.startswith("postgres://"):
        raw_url = raw_url.replace("postgres://", "postgresql://", 1)
    DATABASE_URL = raw_url
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    if os.getenv("REQUIRE_DATABASE_URL") == "1":
        raise RuntimeError("DATABASE_URL is required for this deployment")
    # DB local SQLite por defecto
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DB_PATH = os.getenv("LIGHTWEIGHT_DB_PATH", os.path.join(BASE_DIR, "lightweight.db"))
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    DATABASE_URL = f"sqlite:///{DB_PATH}"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


@event.listens_for(Session, "do_orm_execute")
def filter_user_rows(state):
    user_id = state.session.info.get("user_id")
    if user_id is None or not state.is_select:
        return
    from . import models
    for model in (models.PbGroup, models.ExercisePbGroup, models.Exercise,
                  models.Routine, models.RoutineExercise, models.WorkoutSession,
                  models.SessionExercise, models.SetLog):
        state.statement = state.statement.options(
            with_loader_criteria(model, model.user_id == user_id, include_aliases=True)
        )


@event.listens_for(Session, "before_flush")
def own_new_rows(session, _context, _instances):
    user_id = session.info.get("user_id")
    if user_id is None:
        return
    from . import models
    owned = (models.PbGroup, models.ExercisePbGroup, models.Exercise,
             models.Routine, models.RoutineExercise, models.WorkoutSession,
             models.SessionExercise, models.SetLog)
    for row in session.new:
        if isinstance(row, owned):
            if row.user_id is not None and row.user_id != user_id:
                raise ValueError("Invalid owner")
            row.user_id = user_id


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
