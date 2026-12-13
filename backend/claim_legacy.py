"""Assign pre-account records to a registered user. Run only on the server."""
import sys

from sqlalchemy import update

from .database import SessionLocal
from .models import (Exercise, ExercisePbGroup, PbGroup, Routine,
                     RoutineExercise, SessionExercise, SetLog, User, WorkoutSession)


def main(email: str):
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=email.strip().lower()).first()
        if not user:
            raise SystemExit("Register this email in the app first")
        counts = {}
        for model in (PbGroup, Exercise, ExercisePbGroup, Routine,
                      RoutineExercise, WorkoutSession, SessionExercise, SetLog):
            result = db.execute(update(model).where(model.user_id.is_(None)).values(user_id=user.id))
            counts[model.__tablename__] = result.rowcount
        db.commit()
    print(f"Assigned legacy records to {email}: {counts}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m backend.claim_legacy you@example.com")
    main(sys.argv[1])
