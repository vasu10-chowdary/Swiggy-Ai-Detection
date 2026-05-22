"""
FakeProof AI — ML Detection Pipeline
Orchestrates all fraud detection modules and aggregates scores.

Pipeline stages:
  1. Metadata Analyzer   → EXIF, GPS, timestamps
  2. Compression Analyzer → DCT artifacts, double-JPEG
  3. AI/GAN Detector     → Frequency domain, texture statistics
  4. Duplicate Detector  → CLIP embeddings + FAISS ANN
  5. OCR Analyzer        → Text extraction and mismatch detection
  6. Spatial Analyzer    → Edge coherence, lighting consistency
  7. Scoring Engine      → Weighted aggregation → Trust Score
  8. Explainer           → Plain-language reasoning + heatmap
"""

import time
import logging
import numpy as np
from PIL import Image
from typing import Any
from pathlib import Path

from app.ml.metadata_analyzer import MetadataAnalyzer
from app.ml.compression_analyzer import CompressionAnalyzer
from app.ml.ai_detector import AIGeneratedDetector
from app.ml.duplicate_detector import DuplicateDetector
from app.ml.ocr_analyzer import OCRAnalyzer
from app.ml.spatial_analyzer import SpatialAnalyzer
from app.ml.scoring_engine import ScoringEngine
from app.ml.explainer import ExplainabilityEngine
from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Detector weights (must sum to 1.0) ────────────────────────────────────────
DETECTOR_WEIGHTS = {
    "metadata":    0.15,
    "compression": 0.20,
    "ai_detector": 0.25,
    "duplicate":   0.20,
    "ocr":         0.10,
    "spatial":     0.10,
}


class FraudDetectionPipeline:
    """
    Main fraud detection pipeline.
    Processes an image through all detection modules and returns a comprehensive result.
    """

    def __init__(self):
        logger.info("Initializing FakeProof AI Detection Pipeline...")
        self.metadata_analyzer = MetadataAnalyzer()
        self.compression_analyzer = CompressionAnalyzer()
        self.ai_detector = AIGeneratedDetector()
        self.duplicate_detector = DuplicateDetector()
        self.ocr_analyzer = OCRAnalyzer()
        self.spatial_analyzer = SpatialAnalyzer()
        self.scoring_engine = ScoringEngine(DETECTOR_WEIGHTS)
        self.explainer = ExplainabilityEngine()
        logger.info("Pipeline initialized successfully")

    def analyze(
        self,
        image_path: str,
        claim_id: str,
        claim_type: str,
        check_duplicates: bool = True,
    ) -> dict[str, Any]:
        """
        Run the full fraud detection pipeline on an image.

        Args:
            image_path: Absolute path to the uploaded image file
            claim_id: UUID string of the claim being analyzed
            claim_type: One of 'refund_claim', 'merchant_upload', 'delivery_proof'
            check_duplicates: Whether to run FAISS duplicate search

        Returns:
            Comprehensive analysis dict with all scores, findings, and explainability data
        """
        start_time = time.time()
        logger.info(f"Starting analysis for claim {claim_id} [{claim_type}]")

        try:
            # Load image
            image = Image.open(image_path).convert("RGB")
            image_np = np.array(image)

            # ── Stage 1: Metadata Analysis ─────────────────────────────────────
            logger.debug("Running metadata analysis...")
            metadata_result = self.metadata_analyzer.analyze(image_path)

            # ── Stage 2: Compression Analysis ─────────────────────────────────
            logger.debug("Running compression analysis...")
            compression_result = self.compression_analyzer.analyze(image_path, image_np)

            # ── Stage 3: AI/GAN Detection ──────────────────────────────────────
            logger.debug("Running AI/GAN detection...")
            ai_result = self.ai_detector.analyze(image, image_np)

            # ── Stage 4: Duplicate Detection ───────────────────────────────────
            logger.debug("Running duplicate detection...")
            duplicate_result = self.duplicate_detector.analyze(image, claim_id, check_duplicates)

            # ── Stage 5: OCR Analysis ──────────────────────────────────────────
            logger.debug("Running OCR analysis...")
            ocr_result = self.ocr_analyzer.analyze(image, claim_type)

            # ── Stage 6: Spatial Analysis ──────────────────────────────────────
            logger.debug("Running spatial analysis...")
            spatial_result = self.spatial_analyzer.analyze(image_np)

            # ── Stage 7: Score Aggregation ─────────────────────────────────────
            detector_scores = {
                "metadata":    metadata_result,
                "compression": compression_result,
                "ai_detector": ai_result,
                "duplicate":   duplicate_result,
                "ocr":         ocr_result,
                "spatial":     spatial_result,
            }

            scores = self.scoring_engine.compute(detector_scores)

            # ── Stage 8: Explainability ────────────────────────────────────────
            logger.debug("Generating explanation...")
            explanation = self.explainer.explain(
                image=image,
                image_path=image_path,
                claim_id=claim_id,
                scores=scores,
                detector_scores=detector_scores,
            )

            processing_time_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Analysis complete for claim {claim_id}: "
                f"trust={scores['trust_score']:.1f} "
                f"risk={scores['risk_level']} "
                f"time={processing_time_ms:.0f}ms"
            )

            return {
                "trust_score": scores["trust_score"],
                "fraud_probability": scores["fraud_probability"],
                "ai_generated_probability": scores["ai_generated_probability"],
                "duplicate_probability": scores["duplicate_probability"],
                "manipulation_probability": scores["manipulation_probability"],
                "confidence": scores["confidence"],
                "risk_level": scores["risk_level"],
                "is_flagged": scores["is_flagged"],

                # Per-detector scores
                "detector_scores": {
                    k: {
                        "score": v["score"],
                        "confidence": v["confidence"],
                        "findings": v.get("findings", []),
                    }
                    for k, v in detector_scores.items()
                },

                # Detailed findings per detector
                "metadata_findings": metadata_result.get("details"),
                "compression_findings": compression_result.get("details"),
                "ai_detector_findings": ai_result.get("details"),
                "duplicate_findings": duplicate_result.get("details"),
                "ocr_findings": ocr_result.get("details"),
                "spatial_findings": spatial_result.get("details"),

                # Explainability
                "explanation_text": explanation["text"],
                "heatmap_path": explanation.get("heatmap_path"),
                "anomaly_regions": explanation.get("anomaly_regions", []),

                # Duplicate info
                "duplicate_of_claim_id": duplicate_result.get("matched_claim_id"),
                "similarity_score": duplicate_result.get("similarity_score"),

                # OCR
                "extracted_text": ocr_result.get("extracted_text"),
                "ocr_confidence": ocr_result.get("ocr_confidence"),

                # Embedding for storage
                "embedding": duplicate_result.get("embedding"),

                # Processing metadata
                "processing_time_ms": processing_time_ms,
                "model_version": "1.0.0",
            }

        except Exception as e:
            logger.error(f"Pipeline error for claim {claim_id}: {e}", exc_info=True)
            # Return a safe fallback result rather than crashing
            return self._create_error_result(str(e), time.time() - start_time)

    def _create_error_result(self, error_msg: str, elapsed: float) -> dict[str, Any]:
        """Return a safe fallback analysis result when the pipeline fails."""
        return {
            "trust_score": 50.0,
            "fraud_probability": 0.5,
            "ai_generated_probability": 0.5,
            "duplicate_probability": 0.0,
            "manipulation_probability": 0.5,
            "confidence": 0.1,
            "risk_level": "medium",
            "is_flagged": True,
            "detector_scores": {},
            "metadata_findings": {"error": error_msg},
            "explanation_text": f"Analysis encountered an error: {error_msg}. Manual review required.",
            "heatmap_path": None,
            "anomaly_regions": [],
            "processing_time_ms": elapsed * 1000,
            "model_version": "1.0.0",
        }


# Global singleton — loaded once at startup
_pipeline: FraudDetectionPipeline | None = None


def get_pipeline() -> FraudDetectionPipeline:
    """Get or create the singleton pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = FraudDetectionPipeline()
    return _pipeline
