from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.routers import agent, alerts, dashboard, ingestion, reviews
from app.seed import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db, force=False)
    finally:
        db.close()
    yield


app = FastAPI(
    title="FacilityIQ — AI Operations & Business Review Automation",
    version="1.0.0",
    lifespan=lifespan,
)

# Support exact origins + Vercel preview wildcard regex
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in settings.cors_origin_list if "*" not in o],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(ingestion.router)
app.include_router(agent.router)
app.include_router(reviews.router)
app.include_router(alerts.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "facilityiq-api", "env": settings.app_env}


@app.post("/api/admin/reset-demo")
def reset_demo(db: Session = Depends(get_db)):
    res = seed_database(db, force=True)
    return {"status": "reset", **res}
