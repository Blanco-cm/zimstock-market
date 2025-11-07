from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class AnalysisType(str, Enum):
    SEASONAL = "seasonal"
    TECHNICAL = "technical"
    FUNDAMENTAL = "fundamental"
    COMPREHENSIVE = "comprehensive"

class Recommendation(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    REDUCE = "REDUCE"
    SELL = "SELL"

class RiskLevel(str, Enum):
    VERY_LOW = "VERY_LOW"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"

class TechnicalIndicators(BaseModel):
    rsi: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    moving_avg_20: Optional[float] = None
    moving_avg_50: Optional[float] = None
    moving_avg_200: Optional[float] = None
    bollinger_upper: Optional[float] = None
    bollinger_lower: Optional[float] = None
    bollinger_middle: Optional[float] = None
    stoch_k: Optional[float] = None
    stoch_d: Optional[float] = None
    williams_r: Optional[float] = None
    cci: Optional[float] = None
    adx: Optional[float] = None

class SeasonalAnalysisResponse(BaseModel):
    symbol: str
    analysis_period: str
    monthly_analysis: Dict[str, Any]
    prediction: Dict[str, Any]
    trading_strategies: List[Dict[str, Any]]
    confidence: float
    last_updated: datetime

class TechnicalAnalysisResponse(BaseModel):
    symbol: str
    indicators: TechnicalIndicators
    signals: Dict[str, Any]
    prediction: Dict[str, Any]
    confidence: float
    recommendation: Recommendation
    last_updated: datetime

class FundamentalAnalysisResponse(BaseModel):
    symbol: str
    metrics: Dict[str, Any]
    ratios: Dict[str, Any]
    growth_metrics: Dict[str, Any]
    health_score: float
    recommendation: Recommendation
    last_updated: datetime

class ComprehensiveAnalysisResponse(BaseModel):
    symbol: str
    seasonal: SeasonalAnalysisResponse
    technical: TechnicalAnalysisResponse
    fundamental: FundamentalAnalysisResponse
    overall_recommendation: Recommendation
    overall_confidence: float
    risk_level: RiskLevel
    key_insights: List[str]
    timestamp: datetime

class AnalysisRequest(BaseModel):
    symbol: str
    analysis_type: AnalysisType = AnalysisType.COMPREHENSIVE
    parameters: Optional[Dict[str, Any]] = None

class MLPredictionResponse(BaseModel):
    symbol: str
    predicted_price: float
    confidence: float
    direction: str  # UP, DOWN
    prediction_horizon: str  # 1d, 1w, 1m
    features_importance: Dict[str, float]
    timestamp: datetime

class BacktestResult(BaseModel):
    strategy_id: str
    symbol: str
    total_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    period: Dict[str, datetime]
    trades: List[Dict[str, Any]]
    metrics: Dict[str, float]