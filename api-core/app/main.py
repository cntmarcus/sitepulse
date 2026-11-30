from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.database import get_db
from app.core.redis import get_redis

app = FastAPI(
    title="SitePulse API Core",
    description="Cérebro Administrativo do SitePulse",
    version="0.1.0",
)


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    # 1. Testa se o PostgreSQL responde a uma query simples
    db.execute(text("SELECT 1"))

    # 2. Testa se o Redis responde ao comando PING
    r = get_redis()
    redis_ok = r.ping()

    return {
        "status": "ok",
        "postgres": "conectado",
        "redis": "conectado" if redis_ok else "erro",
    }
