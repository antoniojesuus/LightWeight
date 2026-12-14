# LightWeight

Aplicación de seguimiento de entrenamientos. Cada persona crea una cuenta; sus ejercicios, rutinas y sesiones se guardan en el servidor y se separan por cuenta.

## Cómo está construido

- **Interfaz:** React + TypeScript + Vite + Tailwind CSS + Chart.js. El código está en `frontend/src/`.
- **API:** FastAPI + SQLAlchemy. El código está en `backend/`.
- **Base de datos:** SQLite (`lightweight.db`) por defecto en desarrollo local; PostgreSQL cuando se define `DATABASE_URL`.
- **Build:** `pnpm build` ejecuta la comprobación de TypeScript y Vite, y genera `frontend/dist/`. FastAPI sirve esos archivos y la API desde el mismo servidor. `frontend/dist/` se genera de nuevo en cada build y no se guarda en Git.
- **Despliegue configurado:** Render construye el `Dockerfile` mediante `render.yaml`. La base de datos alojada es Neon PostgreSQL, indicada por `DATABASE_URL`. Render no guarda datos en SQLite.

### Archivos clave

| Archivo | Función |
| --- | --- |
| `frontend/package.json` | Comandos y dependencias del frontend |
| `frontend/vite.config.ts` | Build de Vite, PWA y proxy de desarrollo para `/api` |
| `backend/main.py` | Rutas API y servicio del frontend compilado |
| `backend/database.py` | Selección de PostgreSQL o SQLite |
| `Dockerfile` | Build de frontend y entorno Python de producción |
| `render.yaml` | Servicio de Render y variables necesarias |

## Ejecutar en local

El despliegue usa Python 3.12, Node.js 22 y pnpm 11.19.0 (la versión de pnpm está fijada en `frontend/package.json`). Usa esas mismas versiones en local. Desde la raíz del proyecto:

```bash
pip install -r requirements.txt
cd frontend
pnpm install --frozen-lockfile
pnpm build
cd ..
uvicorn backend.main:app --reload
```

Abre `http://127.0.0.1:8000`. La documentación de la API está en `http://127.0.0.1:8000/docs`. Sin `DATABASE_URL`, se crea `lightweight.db` en la raíz del proyecto.

Para editar la interfaz con recarga en caliente, deja `uvicorn` en una terminal y ejecuta esto en otra:

```bash
cd frontend
pnpm dev
```

Abre la URL que muestra Vite. Durante el desarrollo, Vite redirige `/api` a FastAPI en el puerto 8000. Después de editar el frontend, ejecuta `pnpm build` para actualizar la versión que sirve FastAPI.

## Desplegar en Render

1. Crea un proyecto PostgreSQL en Neon y copia su cadena de conexión.
2. Crea un **Blueprint** de Render desde este repositorio. Render lee `render.yaml` y construye `Dockerfile`.
3. Introduce la cadena de Neon como `DATABASE_URL` cuando Render la solicite.
4. Abre la URL HTTPS del servicio. Render comprueba `/api/health`.

El Dockerfile instala las dependencias del frontend con el lockfile, ejecuta `pnpm build`, instala `requirements.txt` y arranca `uvicorn backend.main:app` en el puerto indicado por Render. `render.yaml` fija `REQUIRE_DATABASE_URL=1`: si falta `DATABASE_URL`, la aplicación falla al arrancar en vez de crear una base SQLite temporal. Haz copias de seguridad de Neon.

### Variables de entorno

| Variable | Local | Render |
| --- | --- | --- |
| `DATABASE_URL` | Opcional. Si se define, usa PostgreSQL en vez de SQLite. | Obligatoria. Cadena de conexión de Neon. |
| `REQUIRE_DATABASE_URL` | No necesaria. | Fijada a `1` en `render.yaml`. Impide usar SQLite por accidente. |
| `LIGHTWEIGHT_DB_PATH` | Opcional. Cambia la ruta del archivo SQLite local. | No se usa. |
| `PORT` | `uvicorn` usa 8000 por defecto. | Puerto HTTP que recibe el contenedor. |

Usa HTTPS en el despliegue para proteger contraseñas y cookies de sesión durante el tránsito.

## Datos anteriores a las cuentas

Al actualizar una base antigua, los registros siguen presentes pero no aparecen hasta asignarlos a una cuenta. Haz una copia de seguridad, registra la cuenta del propietario y ejecuta, con las mismas variables de base de datos que usa la aplicación:

```bash
python -m backend.claim_legacy owner@example.com
```

Ejecuta la asignación una sola vez, antes de añadir registros nuevos a esa cuenta. Luego cierra sesión y vuelve a entrar, o recarga la página.

Si tus datos anteriores están en un archivo SQLite y ahora quieres alojarlos en Neon, importa el archivo en una base Neon **vacía, antes de crear cuentas**. En PowerShell:

```powershell
$env:DATABASE_URL = "postgresql://..."
python -m backend.import_legacy_sqlite old-lightweight.db
```

Después registra la cuenta y ejecuta `python -m backend.claim_legacy owner@example.com` con el mismo `DATABASE_URL`. Comprueba los datos antes de borrar la copia del archivo SQLite. La asignación de propietario no importa datos por sí sola.

## Comprobar cambios

```bash
python -m unittest backend.test_auth_isolation
cd frontend
pnpm typecheck
pnpm test
pnpm build
```

Para los tests de Python, instala primero `requirements-dev.txt`. El build compilado se sirve desde `frontend/dist/`.

## Funciones principales

- **Entrenar:** ejercicios, sesiones libres o desde una rutina, series (kg × repeticiones) y notas.
- **Rutinas:** ejercicios con objetivos de series, repeticiones y peso.
- **Historial:** sesiones anteriores con volumen y detalle.
- **Progreso:** gráficos de peso máximo, 1RM estimado y volumen.
- **Apariencia:** el botón «Modo claro/oscuro» está en la pantalla de acceso y en la barra superior. La elección se guarda en el navegador de cada dispositivo.

Las rutas de la API están documentadas en `/docs` cuando el servidor está en marcha.
