from fastapi import FastAPI

app = FastAPI(
    title="Biwenger AI Coach",
    version="0.1.0",
    description="Entrenador inteligente para Biwenger"
)


@app.get("/")
def home():
    return {
        "status": "online",
        "project": "Biwenger AI Coach",
        "version": "0.1.0"
    }


@app.get("/health")
def health():
    return {
        "server": "ok"
    }