from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.sql import func
from app.database import Base
from datetime import datetime

class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    market = Column(String(50), default="ZSE")
    sector = Column(String(100))
    industry = Column(String(100))
    
    # Current price data
    current_price = Column(Float)
    previous_close = Column(Float)
    open_price = Column(Float)
    day_high = Column(Float)
    day_low = Column(Float)
    volume = Column(Integer)
    change = Column(Float)
    change_percent = Column(Float)
    
    # Fundamental data
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    eps = Column(Float)
    dividend_yield = Column(Float)
    beta = Column(Float)
    
    # Technical indicators
    rsi = Column(Float)
    macd = Column(Float)
    moving_avg_20 = Column(Float)
    moving_avg_50 = Column(Float)
    moving_avg_200 = Column(Float)
    bollinger_upper = Column(Float)
    bollinger_lower = Column(Float)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    last_updated = Column(DateTime, default=func.now(), onupdate=func.now())
    created_at = Column(DateTime, default=func.now())

class StockHistory(Base):
    __tablename__ = "stock_history"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), index=True, nullable=False)
    date = Column(DateTime, nullable=False)
    open_price = Column(Float)
    high_price = Column(Float)
    low_price = Column(Float)
    close_price = Column(Float)
    volume = Column(Integer)
    adjusted_close = Column(Float)
    
    # Technical indicators for historical data
    rsi = Column(Float)
    macd = Column(Float)
    macd_signal = Column(Float)
    macd_histogram = Column(Float)
    moving_avg_20 = Column(Float)
    moving_avg_50 = Column(Float)
    moving_avg_200 = Column(Float)
    bollinger_upper = Column(Float)
    bollinger_lower = Column(Float)
    bollinger_middle = Column(Float)
    
    created_at = Column(DateTime, default=func.now())

class SeasonalPattern(Base):
    __tablename__ = "seasonal_patterns"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), index=True, nullable=False)
    month = Column(Integer, nullable=False)  # 1-12
    year = Column(Integer, nullable=False)
    
    # Performance metrics
    average_return = Column(Float)
    positive_months = Column(Integer)
    total_months = Column(Integer)
    success_rate = Column(Float)
    volatility = Column(Float)
    best_return = Column(Float)
    worst_return = Column(Float)
    
    # Statistical data
    returns_data = Column(JSON)  # Store array of historical returns
    confidence_interval = Column(JSON)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class MarketIndex(Base):
    __tablename__ = "market_indices"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    symbol = Column(String(20), unique=True, nullable=False)
    current_value = Column(Float)
    change = Column(Float)
    change_percent = Column(Float)
    volume = Column(Integer)
    market_cap = Column(Float)
    
    # Components (stored as JSON array of symbols)
    components = Column(JSON)
    
    last_updated = Column(DateTime, default=func.now(), onupdate=func.now())
    created_at = Column(DateTime, default=func.now())