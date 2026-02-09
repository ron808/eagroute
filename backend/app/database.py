# =============================================================================
# DATABASE - Connection and Session Management
# =============================================================================
# This file handles all database connectivity.
#
# Key concepts:
#   - Engine: The connection to the database
#   - SessionLocal: A factory that creates database sessions
#   - Base: The base class for all our SQLAlchemy models
#   - get_db: A dependency that provides a session to our API endpoints
#
# SQLAlchemy 2.0 style is used throughout for modern best practices.
# =============================================================================

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings


# =============================================================================
# Database Engine
# =============================================================================
# The engine is the starting point for any SQLAlchemy application.
# It maintains a pool of connections to the database.

engine = create_engine(
    settings.DATABASE_URL,
    
    # Pool settings for production-ready connection management
    # pool_pre_ping: Test connections before using them (handles stale connections)
    pool_pre_ping=True,
    
    # pool_size: Number of connections to keep open
    pool_size=5,
    
    # max_overflow: Additional connections allowed beyond pool_size
    max_overflow=10,
    
    # echo: Log all SQL statements (useful for debugging, disable in production)
    echo=False,
)


# =============================================================================
# Session Factory
# =============================================================================
# SessionLocal is a factory that creates new database sessions.
# Each session is a "workspace" for database operations.
#
# Important settings:
#   - autocommit=False: We control when to commit transactions
#   - autoflush=False: We control when to flush changes to the database

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# =============================================================================
# Declarative Base
# =============================================================================
# Base is the base class for all our SQLAlchemy models.
# Every model (Node, Restaurant, Bot, Order) will inherit from this.

Base = declarative_base()


# =============================================================================
# Dependency for FastAPI
# =============================================================================
def get_db():
    """
    Dependency that provides a database session to FastAPI endpoints.
    
    This is used with FastAPI's dependency injection system:
    
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    
    The 'yield' keyword makes this a generator, which allows FastAPI
    to run cleanup code (db.close()) after the request is complete.
    
    This pattern ensures:
        1. Each request gets its own database session
        2. The session is properly closed after the request
        3. Even if an error occurs, the session is still closed
    
    Yields:
        Session: A SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =============================================================================
# Database Initialization
# =============================================================================
def init_db():
    """
    Initialize the database by creating all tables.
    
    This function creates all tables defined by models that inherit from Base.
    It's safe to call multiple times - SQLAlchemy only creates tables that
    don't already exist.
    
    Note: In production, use Alembic migrations instead of create_all().
    Migrations provide version control for your database schema.
    """
    # Import all models so SQLAlchemy knows about them
    # This import is done here to avoid circular imports
    from app.models import node, restaurant, bot, order, blocked_edge
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
