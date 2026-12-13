# LightWeight 🏋️

## Accounts and existing data

Each person creates an account using **Create account** and signs in with their email and password. Records are stored on the server and separated by account. The same account can be used on a phone and a computer. Use HTTPS for a hosted deployment so passwords and session cookies are protected in transit.

When upgrading an existing database, old records are kept but are hidden until the owner claims them. Back up the database first. Register the owner's account, then run this command **on the server that has the database**:

```bash
python -m backend.claim_legacy owner@example.com
```

Set `DATABASE_URL` or `LIGHTWEIGHT_DB_PATH` to the same value used by the app when running the command. Sign out and back in, or reload the page, to see the records. Run the claim once, before adding new records to that account.

To run the account isolation tests:

```bash
pip install -r requirements-dev.txt
python -m unittest backend.test_auth_isolation
```

## Free hosted deployment

The repository includes `render.yaml` for a free Render web service. Create a Neon Postgres project first, then create a Render Blueprint from this repository. Enter the Neon connection string as `DATABASE_URL` when Render asks for it. The deployment refuses to start without this variable, because Render's local filesystem is temporary and would lose a SQLite database on restart.

The free Render service sleeps after inactivity and can take about a minute to wake. Keep a database backup. Do not use Render's free Postgres for long-lived workout data; that database expires after 30 days.

Old records on a Fly.io SQLite volume do not move automatically to Neon. Export the old SQLite database or obtain a backup before moving existing records. The `backend.claim_legacy` command only assigns old records **after they are in the new database**.

If you recover the old SQLite file, import it into a new, empty Neon database **before creating an account**:

```bash
DATABASE_URL='postgresql://...' python -m backend.import_legacy_sqlite old-lightweight.db
```

Then register your account and run `python -m backend.claim_legacy owner@example.com` with the same `DATABASE_URL`. Keep the old SQLite file as a backup until the imported data is verified.

App local de seguimiento de entrenamientos en el gimnasio.

**Stack:** FastAPI + SQLAlchemy (SQLite local / PostgreSQL-Neon via `DATABASE_URL`) + React + TypeScript + Vite + Tailwind CSS + Chart.js.

## Estructura

```
02_LightWeight/
├── backend/
│   ├── __init__.py
│   ├── database.py   # engine SQLite/PostgreSQL + SessionLocal + Base
│   ├── models.py     # Exercise, Routine, RoutineExercise, WorkoutSession, SessionExercise, SetLog
│   ├── schemas.py    # Pydantic
│   └── main.py       # FastAPI + endpoints + sirve frontend
├── frontend/
│   ├── src/              # SPA React + TypeScript
│   ├── public/icons/     # iconos de la PWA
│   ├── package.json
│   └── vite.config.ts
├── requirements.txt
└── lightweight.db    # se crea sola al arrancar
```

## Modelo de datos

- **exercises**: catálogo (`name` único, `muscle_group`, `notes`).
- **pb_groups**: agrupaciones personalizables del widget de marcas, independientes del grupo muscular.
- **exercise_pb_groups**: relación muchos-a-muchos entre ejercicios y grupos PB.
- **routines** + **routine_exercises**: planificación (`target_sets/reps/weight`, `position`, `notes`).
- **workout_sessions**: sesión real (`routine_id` opcional, `date`, `notes` global).
- **session_exercises**: ejercicio en sesión (permite añadir/quitar sobre la marcha, `notes` por ejercicio).
- **set_logs**: cada serie (`set_number`, `weight`, `reps`).

Sin tiempos de descanso, según requisito.

## Uso local

```bash
# Backend (una sola vez)
pip install -r requirements.txt

# Frontend (una sola vez y después de cada cambio de dependencias)
cd frontend
pnpm install
pnpm build
cd ..

# App compilada
uvicorn backend.main:app --reload
```

- App: http://127.0.0.1:8000
- Docs API: http://127.0.0.1:8000/docs

Para desarrollar la interfaz con recarga en caliente, usa dos terminales:

```bash
# terminal 1, raíz del proyecto
uvicorn backend.main:app --reload

# terminal 2
cd frontend
pnpm dev
```

El servidor de Vite redirige `/api` a FastAPI. El build final queda en
`frontend/dist/` (ignorado por Git) y FastAPI lo sirve en producción. Verificaciones:

```bash
cd frontend
pnpm typecheck
pnpm test
pnpm build
```

## Flujo

1. **Entrenar**: crea ejercicios en el catálogo, inicia sesión libre o desde rutina, registra series (kg × reps), notas por ejercicio y nota global.
2. **Rutinas**: crea rutinas y añade ejercicios con objetivo (series/reps/kg). Al iniciar sesión desde rutina se clonan los ejercicios y se pre-crean las series objetivo (editables).
3. **Historial**: últimas 20 sesiones con volumen total y detalle `peso×reps`.
4. **Progreso**: elige ejercicio → gráficos de peso máximo + 1RM estimado (Epley) y volumen; además "última vez" para consulta rápida.

## Endpoints principales

- `GET/POST /api/exercises`, `DELETE /api/exercises/{id}`
- `GET/POST /api/routines`, `GET/DELETE /api/routines/{id}`
- `POST /api/routines/{id}/exercises`, `DELETE /api/routines/{id}/exercises/{link_id}`
- `GET/POST /api/sessions`, `GET/PATCH/DELETE /api/sessions/{id}`
- `POST /api/sessions/{id}/exercises`, `PATCH/DELETE /api/session-exercises/{link_id}`
- `POST /api/session-exercises/{link_id}/sets`, `DELETE /api/sets/{id}`
- `GET /api/progress/{exercise_id}`, `GET /api/last/{exercise_id}`
