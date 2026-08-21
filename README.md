# Biwenger AI Coach

Asistente de fantasy football con sincronización real de Biwenger, análisis de
plantilla, optimización de alineaciones y fichajes, inteligencia de rivales y
una interfaz React para gestionar el plan diario.

## Puesta en marcha

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
cd backend
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

Antes de sincronizar datos reales, completa en `backend/.env` al menos
`BIWENGER_EMAIL` y `BIWENGER_PASSWORD`. El backend resuelve automáticamente la
liga y el usuario de la cuenta; `BIWENGER_LEAGUE_ID` y `BIWENGER_USER_ID` solo
son necesarios si la cuenta pertenece a más de una liga y se quiere fijar una
en concreto.

La documentación interactiva de la API queda disponible en
`http://127.0.0.1:8001/docs`.

### Frontend

Requiere Node.js 22 o posterior.

```bash
cd frontend
npm ci
npm run dev
```

Vite sirve la interfaz en `http://localhost:5173` y, por defecto, usa la API en
`http://127.0.0.1:8001`. Se puede cambiar mediante `VITE_API_BASE_URL`.

## Validación

```bash
cd backend
pytest

cd ../frontend
npm run lint
npm run build
```

Los archivos `.env`, bases de datos locales, respuestas de inspección,
dependencias y artefactos de compilación están excluidos del repositorio.
