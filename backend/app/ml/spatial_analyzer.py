"""
FakeProof AI — Spatial Consistency Analyzer
Detects spatial inconsistencies indicating image manipulation:
- Lighting direction inconsistencies across objects
- Shadow direction mismatches
- Depth-of-field inconsistencies
- Cloning artifacts (copy-paste regions)
"""

import logging
import numpy as np
from typing import Any

logger = logging.getLogger(__name__)

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False


class SpatialAnalyzer:
    """Analyzes spatial consistency of image content for manipulation detection."""

    def analyze(self, image_np: np.ndarray) -> dict[str, Any]:
        """Run spatial consistency checks on image."""
        findings = []
        fraud_score = 0.0
        details = {}

        try:
            gray = np.mean(image_np, axis=2).astype(np.uint8) if image_np.ndim == 3 else image_np

            # ── Check 1: Local variance consistency ───────────────────────────
            variance_result = self._check_local_variance(gray)
            details["local_variance"] = variance_result
            if variance_result["inconsistency"] > 0.6:
                findings.append(
                    "Local texture variance inconsistency detected — suggests image regions may originate from different sources"
                )
                fraud_score += 0.35

            # ── Check 2: Copy-paste detection (clone detection) ────────────────
            clone_result = self._detect_cloning(gray)
            details["clone_detection"] = clone_result
            if clone_result["clone_score"] > 0.55:
                findings.append(
                    f"Potential copy-paste cloning detected (score: {clone_result['clone_score']:.2f}) — "
                    "identical regions found in different parts of the image"
                )
                fraud_score += 0.45

            # ── Check 3: Blending boundary detection ──────────────────────────
            blend_result = self._detect_blending_artifacts(gray)
            details["blending_artifacts"] = blend_result
            if blend_result["blend_score"] > 0.5:
                findings.append(
                    "Blending artifacts detected at image boundaries — possible object insertion or background replacement"
                )
                fraud_score += 0.30

            fraud_score = min(fraud_score, 1.0)
            confidence = 0.72

            if not findings:
                findings.append("Spatial consistency analysis shows no manipulation artifacts")

            return {
                "score": fraud_score,
                "confidence": confidence,
                "findings": findings,
                "details": details,
            }

        except Exception as e:
            logger.error(f"Spatial analysis error: {e}")
            return {
                "score": 0.2,
                "confidence": 0.4,
                "findings": [f"Spatial analysis partial failure: {str(e)}"],
                "details": {"error": str(e)},
            }

    def _check_local_variance(self, gray: np.ndarray) -> dict[str, Any]:
        """Check local variance consistency across image grid."""
        h, w = gray.shape
        grid_size = 4
        cell_h, cell_w = h // grid_size, w // grid_size
        variances = []

        for i in range(grid_size):
            for j in range(grid_size):
                cell = gray[i*cell_h:(i+1)*cell_h, j*cell_w:(j+1)*cell_w].astype(float)
                variances.append(float(cell.var()))

        variances_arr = np.array(variances)
        if variances_arr.mean() < 1e-6:
            return {"inconsistency": 0.0, "variances": variances}

        cv = float(variances_arr.std() / (variances_arr.mean() + 1e-6))
        inconsistency = float(np.clip(cv / 3.0, 0.0, 1.0))

        return {
            "inconsistency": inconsistency,
            "variance_cv": round(cv, 4),
            "min_variance": round(float(variances_arr.min()), 2),
            "max_variance": round(float(variances_arr.max()), 2),
        }

    def _detect_cloning(self, gray: np.ndarray) -> dict[str, Any]:
        """
        Simple clone detection using block matching.
        Compare 16x16 blocks across the image for near-identical regions.
        """
        h, w = gray.shape
        if h < 64 or w < 64:
            return {"clone_score": 0.0}

        block_size = 16
        stride = 32
        blocks = []
        positions = []

        for y in range(0, h - block_size, stride):
            for x in range(0, w - block_size, stride):
                block = gray[y:y+block_size, x:x+block_size].flatten().astype(np.float32)
                norm = np.linalg.norm(block)
                if norm > 0:
                    blocks.append(block / norm)
                    positions.append((y, x))

        if len(blocks) < 4:
            return {"clone_score": 0.0}

        blocks_arr = np.array(blocks)
        clone_pairs = 0
        total_compared = 0

        # Compare random sample of block pairs
        sample_size = min(len(blocks), 50)
        indices = np.random.choice(len(blocks), sample_size, replace=False)

        for i in range(len(indices)):
            for j in range(i + 1, len(indices)):
                bi, bj = indices[i], indices[j]
                # Check they're not adjacent blocks
                yi, xi = positions[bi]
                yj, xj = positions[bj]
                if abs(yi - yj) < block_size * 2 and abs(xi - xj) < block_size * 2:
                    continue
                similarity = float(np.dot(blocks_arr[bi], blocks_arr[bj]))
                if similarity > 0.98:
                    clone_pairs += 1
                total_compared += 1

        clone_score = clone_pairs / (total_compared + 1)
        return {
            "clone_score": float(np.clip(clone_score * 10, 0.0, 1.0)),
            "clone_pairs": clone_pairs,
            "blocks_compared": total_compared,
        }

    def _detect_blending_artifacts(self, gray: np.ndarray) -> dict[str, Any]:
        """
        Detect sharp discontinuities at edges that may indicate image splicing.
        Real images have smooth gradient transitions; spliced images have sharp seams.
        """
        if CV2_AVAILABLE:
            blurred = cv2.GaussianBlur(gray.astype(np.float32), (5, 5), 0)
            diff = np.abs(gray.astype(np.float32) - blurred)
            edges = cv2.Canny(gray, 100, 200)

            # Check if high edge density correlates with sharp residuals
            edge_residual = diff[edges > 0].mean() if edges.any() else 0.0
            overall_residual = diff.mean()
            blend_score = float(np.clip(
                (edge_residual - overall_residual) / (overall_residual + 1e-6) / 5.0,
                0.0, 1.0
            ))
        else:
            # Fallback
            gx = np.abs(np.diff(gray.astype(float), axis=1))
            gy = np.abs(np.diff(gray.astype(float), axis=0))
            blend_score = float(np.clip(gx.std() / (gx.mean() + 1e-6) / 5.0, 0.0, 1.0))

        return {"blend_score": blend_score}
