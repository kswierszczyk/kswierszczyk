"""Trading strategies layered on top of HMM regime detection."""

import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.trend import MACD, ADXIndicator, EMAIndicator, SMAIndicator
from ta.volatility import BollingerBands


def compute_technical_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Compute 8 technical indicator signals for entry confirmation.

    Returns DataFrame with boolean columns for each indicator being bullish.
    """
    signals = pd.DataFrame(index=df.index)

    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    # 1. RSI > 50 (bullish momentum)
    rsi = RSIIndicator(close=close, window=14)
    signals["rsi_bullish"] = rsi.rsi() > 50

    # 2. MACD histogram > 0
    macd = MACD(close=close)
    signals["macd_bullish"] = macd.macd_diff() > 0

    # 3. Price above 20-EMA
    ema20 = EMAIndicator(close=close, window=20)
    signals["above_ema20"] = close > ema20.ema_indicator()

    # 4. Price above 50-SMA
    sma50 = SMAIndicator(close=close, window=50)
    signals["above_sma50"] = close > sma50.sma_indicator()

    # 5. ADX > 25 (trending)
    adx = ADXIndicator(high=high, low=low, close=close, window=14)
    signals["adx_trending"] = adx.adx() > 25

    # 6. Stochastic %K > %D (bullish cross)
    stoch = StochasticOscillator(high=high, low=low, close=close)
    signals["stoch_bullish"] = stoch.stoch() > stoch.stoch_signal()

    # 7. Price above Bollinger middle band
    bb = BollingerBands(close=close, window=20, window_dev=2)
    signals["above_bb_mid"] = close > bb.bollinger_mavg()

    # 8. 20-day breakout (price > max of last 20 days)
    signals["breakout_20d"] = close >= close.rolling(20).max()

    return signals.fillna(False)


def apply_entry_filter(
    signals_df: pd.DataFrame,
    min_indicators: int = 7,
) -> pd.Series:
    """Return True where at least min_indicators out of 8 are bullish."""
    bullish_count = signals_df.sum(axis=1)
    return bullish_count >= min_indicators


def compute_bearish_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Compute bearish/defensive signals for short or exit confirmation."""
    signals = pd.DataFrame(index=df.index)

    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    rsi = RSIIndicator(close=close, window=14)
    signals["rsi_bearish"] = rsi.rsi() < 50

    macd = MACD(close=close)
    signals["macd_bearish"] = macd.macd_diff() < 0

    ema20 = EMAIndicator(close=close, window=20)
    signals["below_ema20"] = close < ema20.ema_indicator()

    sma50 = SMAIndicator(close=close, window=50)
    signals["below_sma50"] = close < sma50.sma_indicator()

    bb = BollingerBands(close=close, window=20, window_dev=2)
    signals["below_bb_mid"] = close < bb.bollinger_mavg()

    # 20-day breakdown
    signals["breakdown_20d"] = close <= close.rolling(20).min()

    return signals.fillna(False)


# Regime-specific strategy presets
STRATEGY_PRESETS = {
    "breakout_2020": {
        "description": "Aggressive breakout for inefficient bull markets (2020-style)",
        "bull_min_indicators": 6,
        "leverage_bull": 2.5,
        "leverage_bear": 0.0,
        "use_breakout": True,
        "use_mean_reversion": False,
        "cooldown_hours": 24,
        "min_hold_days": 2,
    },
    "mean_reversion_efficient": {
        "description": "Mean reversion for efficient markets (recent-style)",
        "bull_min_indicators": 7,
        "leverage_bull": 1.5,
        "leverage_bear": 0.5,
        "use_breakout": False,
        "use_mean_reversion": True,
        "cooldown_hours": 48,
        "min_hold_days": 3,
    },
    "conservative": {
        "description": "Conservative approach for high-volatility environments",
        "bull_min_indicators": 8,
        "leverage_bull": 1.0,
        "leverage_bear": 0.0,
        "use_breakout": False,
        "use_mean_reversion": False,
        "cooldown_hours": 72,
        "min_hold_days": 5,
    },
    "adaptive": {
        "description": "Balanced adaptive strategy (default)",
        "bull_min_indicators": 7,
        "leverage_bull": 2.0,
        "leverage_bear": 0.25,
        "use_breakout": True,
        "use_mean_reversion": True,
        "cooldown_hours": 48,
        "min_hold_days": 3,
    },
}
