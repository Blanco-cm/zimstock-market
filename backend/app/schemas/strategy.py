from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class StrategyType(str, Enum):
    SEASONAL = "seasonal"
    TECHNICAL = "technical"
    FUNDAMENTAL = "fundamental"
    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"

class StrategyAction(str, Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    REDUCE = "reduce"

class ConditionOperator(str, Enum):
    EQUALS = "equals"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    BETWEEN = "between"
    CROSSOVER = "crossover"
    CROSSUNDER = "crossunder"

class StrategyCondition(BaseModel):
    field: str
    operator: ConditionOperator
    value: Any
    value2: Optional[Any] = None  # For between operator

class StrategyActionConfig(BaseModel):
    action: StrategyAction
    amount: float  # Can be percentage or fixed amount
    type: str  # "percentage" or "fixed"

class StrategyBase(BaseModel):
    name: str
    description: Optional[str] = None
    strategy_type: StrategyType
    conditions: List[StrategyCondition]
    actions: List[StrategyActionConfig]
    parameters: Optional[Dict[str, Any]] = None

class StrategyCreate(StrategyBase):
    pass

class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[List[StrategyCondition]] = None
    actions: Optional[List[StrategyActionConfig]] = None
    parameters: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None

class StrategyResponse(StrategyBase):
    id: int
    risk_level: str
    max_position_size: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    
    # Performance metrics
    backtest_performance: Optional[Dict[str, Any]] = None
    historical_returns: Optional[Dict[str, Any]] = None
    sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None
    win_rate: Optional[float] = None
    
    is_active: bool
    is_public: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class StrategySignalResponse(BaseModel):
    id: int
    strategy_id: int
    symbol: str
    signal_type: str
    signal_strength: float
    confidence: float
    price: float
    target_price: Optional[float] = None
    stop_loss: Optional[float] = None
    triggered_conditions: List[Dict[str, Any]]
    signal_time: datetime
    expiration_time: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class BacktestRequest(BaseModel):
    strategy: StrategyBase
    symbol: str
    start_date: datetime
    end_date: datetime
    initial_capital: float = 10000.0

class StrategyPerformance(BaseModel):
    strategy_id: int
    total_signals: int
    successful_signals: int
    success_rate: float
    total_return: float
    sharpe_ratio: float
    max_drawdown: float
    current_active_signals: int
    period: Dict[str, datetime]