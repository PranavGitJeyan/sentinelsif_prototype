import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Add current and parent directory to sys.path for seamless local and deployment execution
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
for p in [BACKEND_DIR, PROJECT_ROOT]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from database import init_db, AsyncSessionLocal
    from routes.auth_routes import router as auth_router
    from routes.report_routes import router as report_router
    from routes.dashboard_routes import router as dashboard_router
    from routes.model_routes import router as model_router
except ImportError:
    from backend.database import init_db, AsyncSessionLocal
    from backend.routes.auth_routes import router as auth_router
    from backend.routes.report_routes import router as report_router
    from backend.routes.dashboard_routes import router as dashboard_router
    from backend.routes.model_routes import router as model_router

# SlowAPI Rate Limiter
limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database tables
    await init_db()
    # Pre-seed baseline model if not present
    try:
        from bootstrap_admin import seed_initial_state
    except ImportError:
        from backend.bootstrap_admin import seed_initial_state
    async with AsyncSessionLocal() as session:
        await seed_initial_state(session)
    yield
    # Shutdown logic

app = FastAPI(
    title="SentinelSIF API - SIF Precursor Detection Engine",
    description="Enterprise HSE Decision Support Platform for Oil India Limited (SIH PS 165)",
    version="1.0.0",
    lifespan=lifespan
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS Configuration
# Never use wildcard CORS in production
raw_origins = os.getenv(
    "CORS_ORIGINS", 
    "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:5174,http://127.0.0.1:5175,http://127.0.0.1:3000,http://localhost:8000,https://sentinelsif-prototype.onrender.com"
)
allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app|https://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router)
app.include_router(report_router)
app.include_router(dashboard_router)
app.include_router(model_router)

@app.get("/health", tags=["System"])
async def health_check():
    """
    Health check endpoint for Render, load balancers, and monitoring.
    Never exposes internal database credentials or secrets.
    """
    return {
        "status": "healthy",
        "service": "SentinelSIF",
        "version": "1.0.0",
        "timestamp": os.getenv("DEPLOYMENT_TIMESTAMP", "2026-08-26T00:00:00Z")
    }
