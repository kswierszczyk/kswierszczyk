"""Feature engineering for HMM regime detection."""

import numpy as np
import pandas as pd
import yfinance as yf
from ta.momentum import RSIIndicator
from ta.trend import MACD, ADXIndicator
from ta.volatility import BollingerBands, AverageTrueRange


def fetch_data(
    tickers: list[str],
    period: str = "2y",
    interval: str = "1d",
) -> dict[str, pd.DataFrame]:
    """Fetch OHLCV data from Yahoo Finance for given tickers."""
    data = {}
    for ticker in tickers:
        df = yf.download(ticker, period=period, interval=interval, progress=False)
        if df.empty:
            raise ValueError(f"No data returned for {ticker}")
        # Flatten multi-level columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        # Ensure at least 100 rows
        if len(df) < 100:
            raise ValueError(
                f"Insufficient data for {ticker}: got {len(df)} rows, need >= 100"
            )
        data[ticker] = df
    return data


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build feature matrix from OHLCV data for HMM training."""
    features = pd.DataFrame(index=df.index)

    # Core price features
    features["log_return"] = np.log(df["Close"] / df["Close"].shift(1))
    features["vol_range"] = (df["High"] - df["Low"]) / df["Close"]
    features["vol_change"] = df["Volume"].pct_change()

    # RSI (14-period)
    rsi = RSIIndicator(close=df["Close"], window=14)
    features["rsi"] = rsi.rsi() / 100.0  # normalize to 0-1

    # MACD histogram
    macd = MACD(close=df["Close"])
    features["macd_hist"] = macd.macd_diff()

    # ADX (trend strength)
    adx = ADXIndicator(high=df["High"], low=df["Low"], close=df["Close"], window=14)
    features["adx"] = adx.adx() / 100.0  # normalize to 0-1

    # Bollinger Band %B
    bb = BollingerBands(close=df["Close"], window=20, window_dev=2)
    features["bb_pct"] = bb.bollinger_pband()

    # Average True Range (normalized)
    atr = AverageTrueRange(high=df["High"], low=df["Low"], close=df["Close"], window=14)
    features["atr_norm"] = atr.average_true_range() / df["Close"]

    # Drop NaN rows from indicator warm-up
    features = features.dropna()

    # Replace infinities
    features = features.replace([np.inf, -np.inf], np.nan).dropna()

    return features


def build_all_features(
    tickers: list[str],
    period: str = "2y",
    interval: str = "1d",
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Fetch data and build features for all tickers.

    Returns (raw_data, features) dicts keyed by ticker.
    """
    raw_data = fetch_data(tickers, period, interval)
    features = {}
    for ticker, df in raw_data.items():
        features[ticker] = build_features(df)
    return raw_data, features
