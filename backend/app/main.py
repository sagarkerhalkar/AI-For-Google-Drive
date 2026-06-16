from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.routes import admin, ai, auth, google, health, intelligence

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Permission-aware, multi-organisation Drive intelligence and governance platform.",
    docs_url="/docs",
    redoc_url="/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(health.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(google.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(intelligence.router, prefix="/api/v1")

@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "web": settings.web_origin,
    }
