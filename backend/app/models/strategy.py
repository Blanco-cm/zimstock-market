from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.sql import func
from app.database import Base

class TradingStrategy(Base):
    __tablename__ = "trading_strategies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    strategy_type = Column(String(50), nullable=False)  # seasonal, technical, fundamental
    
    # Configuration
    conditions = Column(JSON, nullable=False)
    actions = Column(JSON, nullable=False)
    parameters = Column(JSON, default={})
    
    # Risk management
    risk_level = Column(String(20), default="MEDIUM")
    max_position_size = Column(Float)
    stop_loss = Column(Float)
    take_profit = Column(Float)
    
    # Performance metrics
    backtest_performance = Column(JSON)
    historical_returns = Column(JSON)
    sharpe_ratio = Column(Float)
    max_drawdown = Column(Float)
    win_rate = Column(Float)
    
    # Activation
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class StrategySignal(Base):
    __tablename__ = "strategy_signals"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, index=True, nullable=False)
    symbol = Column(String(10), index=True, nullable=False)
    signal_type = Column(String(20), nullable=False)  # BUY, SELL, HOLD
    signal_strength = Column(Float)  # 0-1 scale
    confidence = Column(Float)  # 0-1 scale
    
    # Price data at signal time
    price = Column(Float)
    rsi = Column(Float)
    macd = Column(Float)
    volume = Column(Integer)
    
    # Conditions that triggered the signal
    triggered_conditions = Column(JSON)
    
    # Result tracking
    target_price = Column(Float)
    stop_loss = Column(Float)
    actual_result = Column(String(20))  # PROFIT, LOSS, NEUTRAL
    pnl = Column(Float)  # Profit/Loss percentage
    
    signal_time = Column(DateTime, nullable=False)
    expiration_time = Column(DateTime)
    created_at = Column(DateTime, default=func.now())