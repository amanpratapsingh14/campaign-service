from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.api.campaign import router as campaign_router
from app.api.available import router as available_router
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create database tables
    Base.metadata.create_all(bind=engine)
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title="Campaign Management Service",
    version="1.0.0",
    description="CRUD + available discount campaigns with budget, duration, per-customer limits",
    lifespan=lifespan
)

app.include_router(campaign_router)
app.include_router(available_router)