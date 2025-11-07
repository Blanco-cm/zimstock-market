from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    
    # Preferences
    preferences = Column(JSON, default={})
    watchlist = Column(JSON, default=[])  # Array of stock symbols
    
    # Account status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_premium = Column(Boolean, default=False)
    
    # Timestamps
    last_login = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class UserStrategy(Base):
    __tablename__ = "user_strategies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Strategy configuration
    strategy_type = Column(String(50), nullable=False)  # seasonal, technical, fundamental
    conditions = Column(JSON, nullable=False)  # Array of condition objects
    actions = Column(JSON, nullable=False)  # Array of action objects
    
    # Performance tracking
    is_active = Column(Boolean, default=True)
    total_signals = Column(Integer, default=0)
    successful_signals = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)
    total_return = Column(Float, default=0.0)
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())