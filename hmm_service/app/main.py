"""FastAPI application for HMM regime detection service."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    TrainRequest,
    PredictRequest,
    PredictResponse,
    RegimeResult,
    TickerData,
    BacktestRequest,
    BacktestResponse,
    BacktestResult,
    HealthResponse,
)
from .hmm_engine import HMMRegimeDetector
from .features import build_all_features, fetch_data
from .backtester import backtest_ticker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global state
detector = HMMRegimeDetector()
cached_features: dict = {}
cached_raw_data: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Train model on startup with defaults."""
    logger.info("Training HMM model on startup with default tickers...")
    try:
        tickers = ["GOOG", "AMZN", "MSFT"]
        raw_data, features = build_all_features(tickers, period="2y", interval="1d")
        cached_raw_data.update(raw_data)
        cached_features.update(features)
        detector.train(features)
        logger.info("Model trained successfully on startup.")
    except Exception as e:
        logger.error(f"Startup training failed: {e}")
    yield


app = FastAPI(
    title="KARTerminal HMM Service",
    description="Hidden Markov Model regime detection for financial markets",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        model_trained=detector.trained,
        tickers=detector.tickers,
        last_trained=detector.last_trained,
    )


@app.post("/train")
async def train(req: TrainRequest):
    """Train or retrain the HMM model."""
    try:
        raw_data, features = build_all_features(
            req.tickers, req.period, req.interval
        )
        cached_raw_data.clear()
        cached_raw_data.update(raw_data)
        cached_features.clear()
        cached_features.update(features)

        detector.n_regimes = req.n_regimes
        regime_maps = detector.train(features)

        return {
            "status": "trained",
            "tickers": req.tickers,
            "regime_maps": {
                t: {str(k): v for k, v in m.items()}
                for t, m in regime_maps.items()
            },
        }
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/predict", response_model=PredictResponse)
async def predict(req: PredictRequest):
    """Predict current regime for each ticker."""
    if not detector.trained:
        raise HTTPException(status_code=400, detail="Model not trained")

    try:
        # Re-fetch features if tickers differ from cached
        features = cached_features
        raw_data = cached_raw_data
        missing = [t for t in req.tickers if t not in features]
        if missing:
            new_raw, new_feat = build_all_features(missing, period="2y", interval="1d")
            raw_data.update(new_raw)
            features.update(new_feat)
            detector.train(features)

        predictions = detector.predict(features, window=req.window)
        sequences = detector.predict_sequence(features)

        results = []
        ticker_data_list = []

        for ticker in req.tickers:
            if ticker not in predictions:
                continue

            pred = predictions[ticker]
            results.append(
                RegimeResult(
                    ticker=ticker,
                    regime=pred["regime"],
                    regime_id=pred["regime_id"],
                    confidence=pred["confidence"],
                    action=pred["action"],
                    regime_probabilities=pred["regime_probabilities"],
                )
            )

            # Build ticker data for charts
            if ticker in raw_data and ticker in sequences:
                df = raw_data[ticker]
                feat_idx = features[ticker].index
                aligned = df.loc[feat_idx]
                regime_ids, regime_labels = sequences[ticker]

                ticker_data_list.append(
                    TickerData(
                        ticker=ticker,
                        dates=[d.strftime("%Y-%m-%d") for d in aligned.index],
                        open=aligned["Open"].round(2).tolist(),
                        high=aligned["High"].round(2).tolist(),
                        low=aligned["Low"].round(2).tolist(),
                        close=aligned["Close"].round(2).tolist(),
                        volume=aligned["Volume"].tolist(),
                        regimes=regime_ids,
                        regime_labels=regime_labels,
                        returns=(
                            (aligned["Close"].pct_change().fillna(0) * 100)
                            .round(4)
                            .tolist()
                        ),
                    )
                )

        return PredictResponse(results=results, ticker_data=ticker_data_list)
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/backtest", response_model=BacktestResponse)
async def backtest(req: BacktestRequest):
    """Run backtesting for the portfolio."""
    if not detector.trained:
        raise HTTPException(status_code=400, detail="Model not trained")

    try:
        features = cached_features
        raw_data = cached_raw_data
        sequences = detector.predict_sequence(features)

        results = []
        portfolio_returns = []

        for ticker in req.tickers:
            if ticker not in sequences or ticker not in raw_data:
                continue

            regime_ids, _ = sequences[ticker]
            bt = backtest_ticker(
                raw_df=raw_data[ticker],
                regimes=regime_ids,
                regime_map=detector.regime_maps[ticker],
                feature_index=features[ticker].index,
                initial_capital=req.initial_capital,
                leverage_map=req.leverage_map,
                cooldown_days=req.cooldown_hours // 24,
                min_hold_days=req.min_hold_days,
            )

            results.append(
                BacktestResult(
                    ticker=ticker,
                    total_return=bt["total_return"],
                    sharpe_ratio=bt["sharpe_ratio"],
                    max_drawdown=bt["max_drawdown"],
                    win_rate=bt["win_rate"],
                    total_trades=bt["total_trades"],
                    equity_curve=bt["equity_curve"],
                    dates=bt["dates"],
                    regime_returns=bt["regime_returns"],
                )
            )
            portfolio_returns.append(bt["total_return"])

        avg_return = sum(portfolio_returns) / len(portfolio_returns) if portfolio_returns else 0
        avg_sharpe = (
            sum(r.sharpe_ratio for r in results) / len(results) if results else 0
        )
        max_dd = max((r.max_drawdown for r in results), default=0)

        return BacktestResponse(
            results=results,
            portfolio_return=round(avg_return, 2),
            portfolio_sharpe=round(avg_sharpe, 4),
            portfolio_max_drawdown=round(max_dd, 2),
        )
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/strategies")
async def get_strategies():
    """Return available strategy presets."""
    from .strategies import STRATEGY_PRESETS

    return STRATEGY_PRESETS
