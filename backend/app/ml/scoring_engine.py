"""
FakeProof AI — Scoring Engine
Aggregates detector scores into a final Trust Score, Fraud Probability,
and Risk Level classification.
"""

import numpy as np
from typing import Any
from app.core.config import settings


class ScoringEngine:
    """
    Weighted score aggregation engine.
    Combines individual detector outputs into a unified fraud assessment.
    """

    def __init__(self, weights: dict[str, float]):
        """
        Args:
            weights: Dict mapping detector names to their weights (must sum to ~1.0)
        """
        self.weights = weights
        assert abs(sum(weights.values()) - 1.0) < 0.01, "Weights must sum to 1.0"

    def compute(self, detector_scores: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """
        Compute aggregated fraud scores.

        Args:
            detector_scores: Dict of {detector_name: {score, confidence, findings, ...}}

        Returns:
            Dict with trust_score, fraud_probability, risk_level, is_flagged, etc.
        """
        # ── Weighted average fraud probability ─────────────────────────────────
        total_weight = 0.0
        weighted_fraud_score = 0.0
        weighted_confidence = 0.0
        ai_scores = []
        dup_scores = []
        manip_scores = []

        for detector_name, result in detector_scores.items():
            weight = self.weights.get(detector_name, 0.0)
            score = float(result.get("score", 0.0))
            confidence = float(result.get("confidence", 0.7))

            # Weight by both the declared weight and the confidence of this detector
            effective_weight = weight * confidence
            weighted_fraud_score += score * effective_weight
            weighted_confidence += confidence * weight
            total_weight += effective_weight

            # Track specific probabilities
            if detector_name == "ai_detector":
                ai_scores.append(score)
            if detector_name == "duplicate":
                dup_scores.append(score)
            if detector_name in ["compression", "spatial", "metadata"]:
                manip_scores.append(score)

        # Normalize
        fraud_probability = weighted_fraud_score / max(total_weight, 1e-6)
        fraud_probability = float(np.clip(fraud_probability, 0.0, 1.0))

        overall_confidence = float(np.clip(weighted_confidence, 0.0, 1.0))

        # Individual probabilities
        ai_generated_probability = float(np.mean(ai_scores)) if ai_scores else 0.0
        duplicate_probability = float(np.mean(dup_scores)) if dup_scores else 0.0
        manipulation_probability = float(np.mean(manip_scores)) if manip_scores else 0.0

        # ── Trust Score (inverse of fraud probability, 0–100) ──────────────────
        # Apply a non-linear scaling to be stricter at high fraud probabilities
        trust_score = (1.0 - fraud_probability ** 0.8) * 100.0
        trust_score = float(np.clip(trust_score, 0.0, 100.0))

        # ── Risk Level Classification ──────────────────────────────────────────
        if fraud_probability >= settings.FRAUD_HIGH_THRESHOLD:
            risk_level = "critical" if fraud_probability >= 0.90 else "high"
        elif fraud_probability >= settings.FRAUD_MEDIUM_THRESHOLD:
            risk_level = "medium"
        elif fraud_probability >= settings.FRAUD_LOW_THRESHOLD:
            risk_level = "low"
        else:
            risk_level = "low"

        # ── Flag decision ──────────────────────────────────────────────────────
        is_flagged = fraud_probability >= settings.FRAUD_MEDIUM_THRESHOLD

        return {
            "trust_score": round(trust_score, 2),
            "fraud_probability": round(fraud_probability, 4),
            "ai_generated_probability": round(ai_generated_probability, 4),
            "duplicate_probability": round(duplicate_probability, 4),
            "manipulation_probability": round(manipulation_probability, 4),
            "confidence": round(overall_confidence, 4),
            "risk_level": risk_level,
            "is_flagged": is_flagged,
        }
