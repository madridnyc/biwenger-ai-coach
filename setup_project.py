from pathlib import Path

ROOT = Path.cwd()

folders = [
    "backend/app/ai",
    "backend/app/config",
    "backend/app/database",
    "backend/app/models",
    "backend/app/providers",
    "backend/app/repositories",
    "backend/app/routers",
    "backend/app/schemas",
    "backend/app/services",
    "backend/app/utils",
    "backend/tests",
    "backend/data",
    "docs",
    "frontend",
]

files = {
    ".gitignore": "",
    "README.md": "# Biwenger AI Coach\n",
    "backend/.env": "",
    "backend/requirements.txt": "",
    "backend/app/__init__.py": "",
    "backend/app/main.py": "",
    "backend/app/ai/__init__.py": "",
    "backend/app/config/__init__.py": "",
    "backend/app/config/settings.py": "",
    "backend/app/config/logging.py": "",
    "backend/app/database/__init__.py": "",
    "backend/app/database/database.py": "",
    "backend/app/database/models.py": "",
    "backend/app/models/__init__.py": "",
    "backend/app/providers/__init__.py": "",
    "backend/app/providers/base.py": "",
    "backend/app/providers/biwenger.py": "",
    "backend/app/providers/mock.py": "",
    "backend/app/repositories/__init__.py": "",
    "backend/app/repositories/player_repository.py": "",
    "backend/app/routers/__init__.py": "",
    "backend/app/routers/health.py": "",
    "backend/app/routers/system.py": "",
    "backend/app/routers/squad.py": "",
    "backend/app/routers/market.py": "",
    "backend/app/schemas/__init__.py": "",
    "backend/app/schemas/player.py": "",
    "backend/app/schemas/squad.py": "",
    "backend/app/schemas/market.py": "",
    "backend/app/services/__init__.py": "",
    "backend/app/services/auth_service.py": "",
    "backend/app/services/squad_service.py": "",
    "backend/app/services/market_service.py": "",
    "backend/app/services/recommendation_service.py": "",
    "backend/app/services/prediction_service.py": "",
    "backend/app/utils/__init__.py": "",
    "backend/app/utils/helpers.py": "",
    "backend/tests/__init__.py": "",
    "backend/tests/test_health.py": "",
    "backend/tests/test_system.py": "",
    "backend/data/.gitkeep": "",
    "docs/roadmap.md": "# Roadmap\n",
    "frontend/README.md": "# Frontend\n",
}

print("=" * 60)
print(" Creando estructura del proyecto Biwenger AI Coach")
print("=" * 60)

for folder in folders:
    path = ROOT / folder
    path.mkdir(parents=True, exist_ok=True)
    print(f"📁 {folder}")

for file, content in files.items():
    path = ROOT / file
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists():
        path.write_text(content, encoding="utf-8")
        print(f"📄 {file}")
    else:
        print(f"✓ Ya existe: {file}")

print("\n✅ Proyecto preparado correctamente.")