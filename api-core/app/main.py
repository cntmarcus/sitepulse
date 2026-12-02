from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.database import get_db
from app.core.redis import get_redis
from app.routers import onboarding, dashboard

app = FastAPI(
    title="SitePulse API Core",
    description="Cérebro Administrativo do SitePulse",
    version="0.1.0",
)


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    r = get_redis()
    redis_ok = r.ping()

    return {
        "status": "ok",
        "postgres": "conectado",
        "redis": "conectado" if redis_ok else "erro",
    }


app.include_router(onboarding.router)
app.include_router(dashboard.router)  
