import os
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "ZimStocks AI"
    VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", 5000))
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./zimstocks.db")
    
    # Redis (optional)
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    
    # API Keys (optional - for future external APIs)
    FINNHUB_API_KEY: str = os.getenv("FINNHUB_API_KEY", "")
    IEX_CLOUD_API_KEY: str = os.getenv("IEX_CLOUD_API_KEY", "")
    
    # Zimbabwe Stock Exchange API (placeholder for future integration)
    ZSE_API_URL: str = os.getenv("ZSE_API_URL", "https://api.zse.co.zw/v1")
    ZSE_API_KEY: str = os.getenv("ZSE_API_KEY", "")
    
    # Machine Learning
    ML_MODELS_DIR: str = os.getenv("ML_MODELS_DIR", "data/models")
    TRAIN_MODELS: bool = os.getenv("TRAIN_MODELS", "True").lower() == "true"
    
    # Data Settings
    UPDATE_INTERVAL: int = int(os.getenv("UPDATE_INTERVAL", 300))  # 5 minutes
    HISTORICAL_DAYS: int = int(os.getenv("HISTORICAL_DAYS", 365 * 2))  # 2 years
    
    class Config:
        case_sensitive = True

settings = Settings()