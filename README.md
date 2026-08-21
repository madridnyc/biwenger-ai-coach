# Biwenger AI Coach

Aplicación multiusuario para conectar una cuenta de Biwenger, sincronizar una
liga y convertir sus datos en decisiones accionables: once recomendado,
capitán, goleador, riesgos, fichajes, ventas, inteligencia de rivales y guardado
verificado de alineaciones.

## Estado funcional

- Registro, inicio de sesión y sesiones JWT.
- Aislamiento de ligas, plantillas y operaciones por usuario.
- Credenciales de Biwenger cifradas en la base de datos.
- Sincronización real de cuenta, liga, plantilla, mercado, rivales y calendario.
- Edición, validación, envío y verificación de alineaciones en Biwenger.
- Motor de puntuación, predicción, optimización y entrenador proactivo.
- PostgreSQL para datos persistentes y Redis preparado para caché compartida.
- Conectores de OpenAI, Telegram y LALIGA Fantasy declarados y configurables.
- CI de backend, frontend, migraciones e imágenes Docker mediante GitHub Actions.

OpenAI y Telegram se activarán cuando se proporcionen sus credenciales. El
adaptador OAuth de LALIGA Fantasy queda preparado, pero depende de disponer de
acceso oficial a su API.

## Inicio recomendado con Docker

Requisitos: Docker Desktop con Docker Compose.

```bash
cp .env.example .env
docker compose up --build
```

Antes de exponer la aplicación públicamente, sustituye en `.env` las claves y
contraseñas de ejemplo por valores aleatorios largos.

La aplicación queda disponible en:

- Interfaz: `http://localhost:8080`
- API a través del proxy: `http://localhost:8080/api`
- Documentación API: `http://localhost:8080/api/docs`

Al iniciar por primera vez:

1. Registra un usuario de la aplicación.
2. Accede con ese usuario.
3. Introduce el correo y contraseña de Biwenger en **Conexiones externas**.
4. La aplicación valida la cuenta y sincroniza la liga seleccionada.

Para detenerla:

```bash
docker compose down
```

Los datos permanecen en los volúmenes `postgres_data` y `redis_data`. Para una
eliminación deliberada del entorno y sus datos se puede usar
`docker compose down -v`.

## Desarrollo sin Docker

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

### Frontend

Requiere Node.js 22 o posterior.

```bash
cd frontend
npm ci
npm run dev
```

Vite sirve la interfaz en `http://localhost:5173` y usa por defecto
`http://127.0.0.1:8001`. La URL se puede cambiar mediante
`VITE_API_BASE_URL`.

## Variables de los conectores

| Conector | Variables | Estado |
|---|---|---|
| Biwenger | Introducidas por cada usuario desde la interfaz | Operativo |
| OpenAI | `OPENAI_API_KEY`, `OPENAI_MODEL` | Preparado |
| Telegram | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` | Preparado |
| LALIGA Fantasy | `LALIGA_FANTASY_CLIENT_ID`, `LALIGA_FANTASY_CLIENT_SECRET`, `LALIGA_FANTASY_REDIRECT_URI` | Preparado, pendiente de API oficial |

## Validación

```bash
cd backend
pytest -q
alembic upgrade head
alembic check

cd ../frontend
npm run lint
npm run build
```

Cada `push` y pull request ejecuta estas validaciones y construye las dos
imágenes Docker mediante `.github/workflows/ci.yml`.

## Seguridad

- No deben subirse archivos `.env`, bases SQLite, respuestas de inspección ni
  credenciales reales.
- `CREDENTIAL_ENCRYPTION_KEY` cifra las credenciales externas almacenadas.
- En `production` y `staging` se rechaza el arranque con claves de desarrollo.
- Los endpoints de aplicación requieren autenticación y los recursos de liga
  verifican la propiedad del usuario.
