"""Vectorized backtesting engine for regime-based strategies."""

import numpy as np
import pandas as pd
from typing import Optional

from .models import REGIME_LABELS
from .strategies import compute_technical_signals, apply_entry_filter


def backtest_ticker(
    raw_df: pd.DataFrame,
    regimes: list[int],
    regime_map: dict[int, str],
    feature_index: pd.DatetimeIndex,
    initial_capital: float = 100000.0,
    leverage_map: Optional[dict[str, float]] = None,
    cooldown_days: int = 2,
    min_hold_days: int = 3,
    min_indicators: int = 7,
) -> dict:
    """Run vectorized backtest for a single ticker.

    Args:
        raw_df: OHLCV DataFrame
        regimes: List of regime IDs aligned with feature_index
        regime_map: {state_id: label}
        feature_index: DatetimeIndex of the feature DataFrame
        initial_capital: Starting capital
        leverage_map: {regime_label: leverage_multiplier}
        cooldown_days: Days to wait after a regime change
        min_hold_days: Minimum days to hold a position
        min_indicators: Min bullish indicators for entry

    Returns:
        Dict with backtest metrics and equity curve
    """
    if leverage_map is None:
        leverage_map = {
            "Strong Bull": 2.0,
            "Bull": 1.5,
            "Choppy Bull": 1.0,
            "Sideways": 0.0,
            "Choppy Bear": 0.5,
            "Bear": 0.25,
            "Crash": 0.0,
        }

    # Align raw data with feature index
    aligned = raw_df.loc[feature_index].copy()
    aligned["regime_id"] = regimes
    aligned["regime_label"] = [regime_map.get(r, "Unknown") for r in regimes]
    aligned["returns"] = np.log(aligned["Close"] / aligned["Close"].shift(1))

    # Technical signals for entry confirmation
    tech_signals = compute_technical_signals(aligned)
    aligned["entry_confirmed"] = apply_entry_filter(tech_signals, min_indicators)

    # Compute leverage per bar
    aligned["leverage"] = aligned["regime_label"].map(leverage_map).fillna(0.0)

    # Apply cooldown: zero leverage for cooldown_days after regime change
    regime_changed = aligned["regime_id"] != aligned["regime_id"].shift(1)
    cooldown_mask = pd.Series(False, index=aligned.index)
    change_dates = aligned.index[regime_changed]
    for cd in change_dates:
        loc = aligned.index.get_loc(cd)
        end_loc = min(loc + cooldown_days, len(aligned))
        cooldown_mask.iloc[loc:end_loc] = True
    aligned.loc[cooldown_mask, "leverage"] = 0.0

    # Apply min_hold: once in a position, hold for at least min_hold_days
    # (simplified: don't reduce leverage within min_hold window)
    position_started = (aligned["leverage"] > 0) & (
        aligned["leverage"].shift(1).fillna(0) == 0
    )
    for ps_date in aligned.index[position_started]:
        loc = aligned.index.get_loc(ps_date)
        end_loc = min(loc + min_hold_days, len(aligned))
        hold_leverage = aligned.loc[ps_date, "leverage"]
        aligned.iloc[loc:end_loc, aligned.columns.get_loc("leverage")] = hold_leverage

    # For bull regimes, require entry confirmation
    bull_regimes = {"Strong Bull", "Bull", "Choppy Bull"}
    for i in range(len(aligned)):
        label = aligned.iloc[i]["regime_label"]
        if label in bull_regimes and not aligned.iloc[i]["entry_confirmed"]:
            aligned.iloc[i, aligned.columns.get_loc("leverage")] *= 0.5

    # Strategy returns = leverage * daily returns
    aligned["strategy_returns"] = aligned["leverage"] * aligned["returns"]
    aligned = aligned.dropna(subset=["strategy_returns"])

    # Equity curve
    equity = initial_capital * np.exp(aligned["strategy_returns"].cumsum())
    equity_list = equity.tolist()

    # Metrics
    total_return = (equity.iloc[-1] / initial_capital - 1) * 100 if len(equity) > 0 else 0.0
    daily_rets = aligned["strategy_returns"]
    sharpe = (
        (daily_rets.mean() / daily_rets.std() * np.sqrt(252))
        if daily_rets.std() > 0
        else 0.0
    )

    # Max drawdown
    rolling_max = equity.expanding().max()
    drawdowns = (equity - rolling_max) / rolling_max
    max_drawdown = abs(drawdowns.min()) * 100 if len(drawdowns) > 0 else 0.0

    # Win rate (days with positive returns when leveraged)
    active_days = daily_rets[aligned["leverage"] > 0]
    win_rate = (
        (active_days > 0).sum() / len(active_days) * 100
        if len(active_days) > 0
        else 0.0
    )

    # Count trades (regime transitions with leverage > 0)
    leverage_active = aligned["leverage"] > 0
    trade_starts = leverage_active & (~leverage_active.shift(1).fillna(False))
    total_trades = int(trade_starts.sum())

    # Per-regime returns
    regime_returns = {}
    for label in REGIME_LABELS:
        mask = aligned["regime_label"] == label
        if mask.any():
            r = aligned.loc[mask, "strategy_returns"].sum() * 100
            regime_returns[label] = round(float(r), 2)
        else:
            regime_returns[label] = 0.0

    return {
        "total_return": round(float(total_return), 2),
        "sharpe_ratio": round(float(sharpe), 4),
        "max_drawdown": round(float(max_drawdown), 2),
        "win_rate": round(float(win_rate), 2),
        "total_trades": total_trades,
        "equity_curve": [round(e, 2) for e in equity_list],
        "dates": [d.strftime("%Y-%m-%d") for d in equity.index],
        "regime_returns": regime_returns,
    }
