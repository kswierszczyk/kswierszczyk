"""Core HMM engine for market regime detection."""

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from sklearn.preprocessing import StandardScaler
from datetime import datetime
from typing import Optional

from .models import REGIME_LABELS


class HMMRegimeDetector:
    """Hidden Markov Model-based market regime detector.

    Detects 7 regimes: Strong Bull, Bull, Choppy Bull, Sideways,
    Choppy Bear, Bear, Crash — based on return distributions and
    volatility characteristics of each hidden state.
    """

    def __init__(self, n_regimes: int = 7):
        self.n_regimes = n_regimes
        self.models: dict[str, GaussianHMM] = {}
        self.scalers: dict[str, StandardScaler] = {}
        self.regime_maps: dict[str, dict[int, str]] = {}
        self.trained: bool = False
        self.tickers: list[str] = []
        self.last_trained: Optional[str] = None

    def train(
        self,
        features_dict: dict[str, pd.DataFrame],
    ) -> dict[str, dict[int, str]]:
        """Train per-ticker HMM models.

        Args:
            features_dict: {ticker: DataFrame of features}

        Returns:
            {ticker: {state_id: regime_label}} mapping
        """
        self.tickers = list(features_dict.keys())
        all_regime_maps = {}

        for ticker, feat_df in features_dict.items():
            X = feat_df.values.copy()

            # Standardize features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)

            # Train HMM
            model = GaussianHMM(
                n_components=self.n_regimes,
                covariance_type="full",
                n_iter=1000,
                random_state=42,
                tol=0.01,
            )
            model.fit(X_scaled)

            # Map states to regime labels by sorting on mean return (first feature)
            # The scaler's first feature corresponds to log_return
            state_means = model.means_[:, 0]  # mean of first feature (log_return)
            state_vars = np.array(
                [model.covars_[i][0, 0] for i in range(self.n_regimes)]
            )  # variance of first feature

            # Sort states: highest mean return -> lowest
            sorted_indices = np.argsort(state_means)[::-1]

            # Assign labels based on sorted order
            labels = REGIME_LABELS[: self.n_regimes]
            regime_map = {}
            for rank, state_id in enumerate(sorted_indices):
                if rank < len(labels):
                    regime_map[int(state_id)] = labels[rank]
                else:
                    regime_map[int(state_id)] = f"Regime_{state_id}"

            self.models[ticker] = model
            self.scalers[ticker] = scaler
            self.regime_maps[ticker] = regime_map
            all_regime_maps[ticker] = regime_map

        self.trained = True
        self.last_trained = datetime.utcnow().isoformat()
        return all_regime_maps

    def predict(
        self,
        features_dict: dict[str, pd.DataFrame],
        window: int = 60,
    ) -> dict[str, dict]:
        """Predict current regime for each ticker.

        Returns:
            {ticker: {regime, regime_id, confidence, action, probabilities}}
        """
        if not self.trained:
            raise RuntimeError("Model not trained. Call train() first.")

        results = {}
        for ticker in features_dict:
            if ticker not in self.models:
                continue

            feat_df = features_dict[ticker]
            recent = feat_df.iloc[-window:].values
            X_scaled = self.scalers[ticker].transform(recent)

            # Predict state sequence
            states = self.models[ticker].predict(X_scaled)
            current_state = int(states[-1])

            # Get state probabilities
            log_probs = self.models[ticker].score_samples(X_scaled)
            posteriors = log_probs[1]  # state posteriors
            current_probs = posteriors[-1]

            confidence = float(current_probs[current_state])
            regime_label = self.regime_maps[ticker].get(
                current_state, f"Unknown_{current_state}"
            )

            # Map regime to trading action
            action = self._regime_to_action(regime_label)

            # Build probability dict
            prob_dict = {}
            for state_id, prob in enumerate(current_probs):
                label = self.regime_maps[ticker].get(state_id, f"State_{state_id}")
                prob_dict[label] = round(float(prob), 4)

            results[ticker] = {
                "regime": regime_label,
                "regime_id": current_state,
                "confidence": round(confidence, 4),
                "action": action,
                "regime_probabilities": prob_dict,
            }

        return results

    def predict_sequence(
        self,
        features_dict: dict[str, pd.DataFrame],
    ) -> dict[str, tuple[list[int], list[str]]]:
        """Predict full regime sequence for each ticker.

        Returns:
            {ticker: (regime_ids, regime_labels)} for all data points
        """
        if not self.trained:
            raise RuntimeError("Model not trained. Call train() first.")

        results = {}
        for ticker in features_dict:
            if ticker not in self.models:
                continue

            X = features_dict[ticker].values
            X_scaled = self.scalers[ticker].transform(X)
            states = self.models[ticker].predict(X_scaled)
            labels = [
                self.regime_maps[ticker].get(int(s), f"Unknown_{s}") for s in states
            ]
            results[ticker] = (states.tolist(), labels)

        return results

    @staticmethod
    def _regime_to_action(regime: str) -> str:
        """Map regime label to trading action."""
        action_map = {
            "Strong Bull": "Aggressive",
            "Bull": "Aggressive",
            "Choppy Bull": "Moderate",
            "Sideways": "Inactive",
            "Choppy Bear": "Defensive",
            "Bear": "Defensive",
            "Crash": "Inactive",
        }
        return action_map.get(regime, "Inactive")
