from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal

class StockBase(BaseModel):
    symbol: str
    name: str
    market: str = "ZSE"
    sector: Optional[str] = None
    industry: Optional[str] = None

class StockCreate(StockBase):
    pass

class StockUpdate(BaseModel):
    current_price: Optional[float] = None
    volume: Optional[int] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None

class StockResponse(StockBase):
    id: int
    current_price: Optional[float]
    previous_close: Optional[float]
    change: Optional[float]
    change_percent: Optional[float]
    volume: Optional[int]
    market_cap: Optional[float]
    pe_ratio: Optional[float]
    eps: Optional[float]
    dividend_yield: Optional[float]
    
    # Technical indicators
    rsi: Optional[float]
    macd: Optional[float]
    moving_avg_20: Optional[float]
    moving_avg_50: Optional[float]
    moving_avg_200: Optional[float]
    
    last_updated: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class StockHistoryBase(BaseModel):
    symbol: str
    date: datetime
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: int
    adjusted_close: Optional[float] = None

class StockHistoryCreate(StockHistoryBase):
    pass

class StockHistoryResponse(StockHistoryBase):
    id: int
    rsi: Optional[float] = None
    macd: Optional[float] = None
    moving_avg_20: Optional[float] = None
    moving_avg_50: Optional[float] = None
    moving_avg_200: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class SeasonalPatternBase(BaseModel):
    symbol: str
    month: int
    year: int
    average_return: float
    success_rate: float
    volatility: float

class SeasonalPatternResponse(SeasonalPatternBase):
    id: int
    positive_months: int
    total_months: int
    best_return: float
    worst_return: float
    returns_data: Optional[Dict[str, Any]] = None
    confidence_interval: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class MarketIndexBase(BaseModel):
    name: str
    symbol: str
    current_value: float
    change: float
    change_percent: float

class MarketIndexResponse(MarketIndexBase):
    id: int
    volume: Optional[int] = None
    market_cap: Optional[float] = None
    components: Optional[List[str]] = None
    last_updated: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True

class StockSearchResponse(BaseModel):
    symbol: str
    name: str
    market: str
    current_price: Optional[float]
    change_percent: Optional[float]
    volume: Optional[int]

class StockQuoteResponse(BaseModel):
    symbol: str
    price: float
    change: float
    change_percent: float
    volume: int
    timestamp: datetime

class BulkStockResponse(BaseModel):
    stocks: List[StockResponse]
    total: int
    page: int
    size: int