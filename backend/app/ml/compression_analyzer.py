"""
FakeProof AI — Compression Artifact Analyzer
Detects JPEG compression anomalies including:
- Double-JPEG compression fingerprints
- Block artifact inconsistencies (8x8 DCT block boundaries)
- Compression history mismatch
- High-frequency noise patterns from re-saves
"""

import logging
import numpy as np
from PIL import Image
from typing import Any

logger = logging.getLogger(__name__)

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logger.warning("OpenCV not available, using numpy fallback for compression analysis")


class CompressionAnalyzer:
    """
    Analyzes JPEG compression artifacts to detect image manipulation.

    Double-JPEG compression is a strong indicator that an image was edited
    and re-saved, as the DCT block boundaries will be misaligned between
    the original and re-saved versions.
    """

    def analyze(self, image_path: str, image_np: np.ndarray) -> dict[str, Any]:
        """
        Analyze compression artifacts in an image.

        Args:
            image_path: Path to the image file
            image_np: Pre-loaded numpy array of the image (RGB)

        Returns:
            dict with score, confidence, findings, details
        """
        findings = []
        fraud_score = 0.0
        details = {}

        try:
            # Convert to grayscale for DCT analysis
            if CV2_AVAILABLE:
                gray = cv2.cvtColor(image_np, cv2.COLOR_RGB2GRAY)
            else:
                gray = np.mean(image_np, axis=2).astype(np.uint8)

            # ── Analysis 1: Block artifact strength ───────────────────────────
            block_score = self._analyze_block_artifacts(gray)
            details["block_artifact_score"] = round(block_score, 4)

            if block_score > 0.6:
                findings.append(f"Strong DCT block artifacts detected (score: {block_score:.2f}) — indicates multiple compression passes")
                fraud_score += 0.4
            elif block_score > 0.35:
                findings.append(f"Moderate block artifacts detected (score: {block_score:.2f}) — possible re-compression")
                fraud_score += 0.2

            # ── Analysis 2: Double JPEG detection ─────────────────────────────
            double_jpeg_score = self._detect_double_jpeg(gray)
            details["double_jpeg_score"] = round(double_jpeg_score, 4)

            if double_jpeg_score > 0.65:
                findings.append("Double JPEG compression fingerprint detected — image was likely re-saved after editing")
                fraud_score += 0.45
            elif double_jpeg_score > 0.4:
                findings.append("Possible double JPEG compression — image may have been processed")
                fraud_score += 0.2

            # ── Analysis 3: Noise inconsistency across regions ─────────────────
            noise_inconsistency = self._analyze_noise_consistency(gray)
            details["noise_inconsistency"] = round(noise_inconsistency, 4)

            if noise_inconsistency > 0.5:
                findings.append(f"Inconsistent noise patterns across image regions — regions may be from different sources")
                fraud_score += 0.35
            elif noise_inconsistency > 0.25:
                findings.append("Slightly inconsistent noise patterns — minor editing artifacts detected")
                fraud_score += 0.15

            # ── Analysis 4: High-frequency energy distribution ─────────────────
            hf_analysis = self._analyze_high_frequency(gray)
            details["high_freq_ratio"] = round(hf_analysis["ratio"], 4)
            details["high_freq_peaks"] = hf_analysis["peaks"]

            if hf_analysis["ratio"] > 0.7:
                findings.append("Anomalous high-frequency energy distribution — common in AI-generated or heavily edited images")
                fraud_score += 0.3

            # Clamp score
            fraud_score = min(fraud_score, 1.0)
            confidence = 0.82 if CV2_AVAILABLE else 0.65

            if not findings:
                findings.append("No compression anomalies detected — image appears naturally compressed")

            return {
                "score": fraud_score,
                "confidence": confidence,
                "findings": findings,
                "details": details,
            }

        except Exception as e:
            logger.error(f"Compression analysis error: {e}")
            return {
                "score": 0.3,
                "confidence": 0.4,
                "findings": [f"Compression analysis partial failure: {str(e)}"],
                "details": {"error": str(e)},
            }

    def _analyze_block_artifacts(self, gray: np.ndarray) -> float:
        """
        Measure strength of 8x8 DCT block boundary artifacts.
        Strong artifacts suggest multiple JPEG compression passes.
        """
        h, w = gray.shape
        # Crop to multiple of 8 for block analysis
        h8, w8 = (h // 8) * 8, (w // 8) * 8
        if h8 < 16 or w8 < 16:
            return 0.0

        img_crop = gray[:h8, :w8].astype(np.float64)

        # Compute horizontal differences at 8-pixel intervals (block boundaries)
        boundary_diff = np.abs(np.diff(img_crop[:, 7::8], axis=1)).mean()
        interior_diff = np.abs(np.diff(img_crop, axis=1)).mean()

        if interior_diff < 1e-6:
            return 0.0

        # Block boundary ratio — high ratio = strong block artifacts
        ratio = boundary_diff / (interior_diff + 1e-6)
        return float(np.clip(ratio / 2.0, 0.0, 1.0))

    def _detect_double_jpeg(self, gray: np.ndarray) -> float:
        """
        Detect double JPEG compression using DCT coefficient histograms.
        Double-compressed images show periodic dips in the coefficient histogram.
        """
        try:
            h, w = gray.shape
            h8, w8 = (h // 8) * 8, (w // 8) * 8
            if h8 < 64 or w8 < 64:
                return 0.0

            img_float = gray[:h8, :w8].astype(np.float64) / 255.0
            coefficients = []

            # Sample blocks and compute variance (proxy for DCT energy)
            step = 16
            for y in range(0, h8 - 8, step):
                for x in range(0, w8 - 8, step):
                    block = img_float[y:y+8, x:x+8]
                    coefficients.append(float(np.var(block)))

            if not coefficients:
                return 0.0

            coeffs_arr = np.array(coefficients)
            hist, _ = np.histogram(coeffs_arr, bins=32, range=(0, coeffs_arr.max() + 1e-6))

            # Double JPEG creates periodic valleys in the histogram
            # Detect periodicity using autocorrelation
            hist_norm = (hist - hist.mean()) / (hist.std() + 1e-6)
            autocorr = np.correlate(hist_norm, hist_norm, mode='full')
            autocorr = autocorr[len(autocorr)//2:]

            # Check for periodic peaks (characteristic of double JPEG)
            if len(autocorr) > 4:
                # Find secondary peaks
                secondary_peaks = []
                for i in range(2, min(len(autocorr)-1, 16)):
                    if autocorr[i] > autocorr[i-1] and autocorr[i] > autocorr[i+1] and autocorr[i] > 0.3:
                        secondary_peaks.append(i)

                periodicity_score = min(len(secondary_peaks) / 3.0, 1.0)
                return float(periodicity_score)

            return 0.0

        except Exception as e:
            logger.debug(f"Double JPEG detection failed: {e}")
            return 0.0

    def _analyze_noise_consistency(self, gray: np.ndarray) -> float:
        """
        Check if noise level is consistent across image regions.
        Inconsistent noise levels indicate image splicing (copy-paste forgery).
        """
        h, w = gray.shape
        if h < 64 or w < 64:
            return 0.0

        # Divide image into a 4x4 grid and compute noise in each cell
        grid_h, grid_w = h // 4, w // 4
        noise_levels = []

        for i in range(4):
            for j in range(4):
                cell = gray[i*grid_h:(i+1)*grid_h, j*grid_w:(j+1)*grid_w].astype(np.float64)
                # Estimate noise as standard deviation of local differences
                diff_h = np.abs(np.diff(cell, axis=0)).std()
                diff_v = np.abs(np.diff(cell, axis=1)).std()
                noise_levels.append((diff_h + diff_v) / 2.0)

        noise_arr = np.array(noise_levels)
        if noise_arr.mean() < 1e-6:
            return 0.0

        # Coefficient of variation — high variation = inconsistent noise
        cv = noise_arr.std() / (noise_arr.mean() + 1e-6)
        return float(np.clip(cv / 1.5, 0.0, 1.0))

    def _analyze_high_frequency(self, gray: np.ndarray) -> dict[str, Any]:
        """
        Analyze the distribution of high-frequency energy using FFT.
        AI-generated images often have unusual HF distributions.
        """
        try:
            # Apply FFT
            f = np.fft.fft2(gray.astype(np.float64))
            fshift = np.fft.fftshift(f)
            magnitude = np.log1p(np.abs(fshift))

            h, w = magnitude.shape
            cy, cx = h // 2, w // 2
            radius = min(h, w) // 4

            # Create masks for low and high frequency regions
            y, x = np.ogrid[:h, :w]
            dist = np.sqrt((y - cy)**2 + (x - cx)**2)

            low_mask = dist < radius
            high_mask = dist >= radius

            low_energy = magnitude[low_mask].mean()
            high_energy = magnitude[high_mask].mean()

            ratio = high_energy / (low_energy + 1e-6)

            # Find spectral peaks in high-frequency region
            hf_region = magnitude.copy()
            hf_region[low_mask] = 0
            threshold = hf_region.max() * 0.85
            peaks = int((hf_region > threshold).sum())

            return {"ratio": float(ratio), "peaks": peaks}

        except Exception:
            return {"ratio": 0.5, "peaks": 0}
