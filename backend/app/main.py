# =============================================================================
# MAIN - FastAPI Application Entry Point
# =============================================================================
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, SessionLocal
from app.utils.data_loader import load_initial_data
from app.routers import grid_router, bots_router, orders_router, simulation_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    print("=" * 60)
    print("🚀 Starting EagRoute API...")
    print("=" * 60)
    
    # Initialize database
    print("\n📦 Initializing database...")
    init_db()
    print("✅ Database initialized!")
    
    # Load initial data
    db = SessionLocal()
    try:
        load_initial_data(db)
    finally:
        db.close()
    
    print("=" * 60)
    print(f"✨ EagRoute API is ready!")
    print(f"📍 Environment: {settings.ENVIRONMENT}")
    print(f"🔗 API Docs: http://localhost:8000/docs")
    print("=" * 60)
    
    yield
    
    print("👋 Shutting down EagRoute API...")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="Route Optimization Delivery Bot System",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check
@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "EagRoute API is running", "version": "1.0.0"}

@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "environment": settings.ENVIRONMENT}

# Include routers
app.include_router(grid_router, prefix="/api/grid", tags=["Grid"])
app.include_router(bots_router, prefix="/api/bots", tags=["Bots"])
app.include_router(orders_router, prefix="/api/orders", tags=["Orders"])
app.include_router(simulation_router, prefix="/api/simulation", tags=["Simulation"])
