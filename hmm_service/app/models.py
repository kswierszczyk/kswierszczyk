"""Pydantic models for HMM service API."""

from pydantic import BaseModel, Field
from typing import Optional


REGIME_LABELS = [
    "Strong Bull",
    "Bull",
    "Choppy Bull",
    "Sideways",
    "Choppy Bear",
    "Bear",
    "Crash",
]


class TrainRequest(BaseModel):
    tickers: list[str] = Field(default=["GOOG", "AMZN", "MSFT"])
    period: str = Field(default="2y", description="yfinance period string")
    interval: str = Field(default="1d", description="yfinance interval string")
    n_regimes: int = Field(default=7, ge=2, le=10)


class PredictRequest(BaseModel):
    tickers: list[str] = Field(default=["GOOG", "AMZN", "MSFT"])
    window: int = Field(default=60, ge=10)


class RegimeResult(BaseModel):
    ticker: str
    regime: str
    regime_id: int
    confidence: float
    action: str  # "Aggressive", "Defensive", "Inactive"
    regime_probabilities: dict[str, float]


class TickerData(BaseModel):
    ticker: str
    dates: list[str]
    open: list[float]
    high: list[float]
    low: list[float]
    close: list[float]
    volume: list[float]
    regimes: list[int]
    regime_labels: list[str]
    returns: list[float]


class PredictResponse(BaseModel):
    results: list[RegimeResult]
    ticker_data: list[TickerData]


class BacktestRequest(BaseModel):
    tickers: list[str] = Field(default=["GOOG", "AMZN", "MSFT"])
    period: str = Field(default="2y")
    initial_capital: float = Field(default=100000.0)
    leverage_map: dict[str, float] = Field(
        default={
            "Strong Bull": 2.0,
            "Bull": 1.5,
            "Choppy Bull": 1.0,
            "Sideways": 0.0,
            "Choppy Bear": 0.5,
            "Bear": 0.25,
            "Crash": 0.0,
        }
    )
    cooldown_hours: int = Field(default=48)
    min_hold_days: int = Field(default=3)


class BacktestResult(BaseModel):
    ticker: str
    total_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    equity_curve: list[float]
    dates: list[str]
    regime_returns: dict[str, float]


class BacktestResponse(BaseModel):
    results: list[BacktestResult]
    portfolio_return: float
    portfolio_sharpe: float
    portfolio_max_drawdown: float


class HealthResponse(BaseModel):
    status: str
    model_trained: bool
    tickers: list[str]
    last_trained: Optional[str] = None
