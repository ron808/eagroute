# =============================================================================
# CONFIG - Application Settings
# =============================================================================
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "EagRoute"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "postgresql+psycopg2://eagroute:eagroute123@localhost:5432/eagroute"
    
    # Simulation
    TOTAL_BOTS: int = 5
    BOT_MAX_CAPACITY: int = 3
    SIMULATION_TICK_INTERVAL: float = 1.0
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Singleton instance
settings = get_settings()
