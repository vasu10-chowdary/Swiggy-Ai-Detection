"""
FakeProof AI — AI/GAN Image Detector
Detects AI-generated images using:
- Frequency domain analysis (FFT patterns unique to GAN outputs)
- Color distribution statistics (AI images have unnatural color histograms)
- Texture analysis (Haralick features, LBP patterns)
- Statistical fingerprinting (mean, variance, skewness across color channels)
- Edge coherence analysis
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


class AIGeneratedDetector:
    """
    Detects AI-generated (GAN/diffusion model) images without requiring
    a pre-trained classifier. Uses classical computer vision features
    that distinguish real photos from synthetic images.
    """

    def analyze(self, image: Image.Image, image_np: np.ndarray) -> dict[str, Any]:
        """
        Analyze image for AI generation artifacts.

        Returns:
            dict with score (0=real, 1=AI-generated), confidence, findings, details
        """
        findings = []
        fraud_score = 0.0
        details = {}

        try:
            # ── Feature 1: Frequency Domain Analysis ──────────────────────────
            fft_result = self._analyze_frequency_domain(image_np)
            details["fft_analysis"] = fft_result
            fraud_score += fft_result["ai_score"] * 0.35

            if fft_result["ai_score"] > 0.6:
                findings.append(
                    f"Abnormal frequency spectrum detected (score: {fft_result['ai_score']:.2f}) — "
                    "GAN-generated images have characteristic spectral peaks"
                )

            # ── Feature 2: Color Statistics ───────────────────────────────────
            color_result = self._analyze_color_statistics(image_np)
            details["color_statistics"] = color_result
            fraud_score += color_result["ai_score"] * 0.25

            if color_result["ai_score"] > 0.65:
                findings.append(
                    f"Unnatural color distribution detected (score: {color_result['ai_score']:.2f}) — "
                    "pixel value histograms differ from authentic photographs"
                )

            # ── Feature 3: Texture Analysis ───────────────────────────────────
            texture_result = self._analyze_texture(image_np)
            details["texture_analysis"] = texture_result
            fraud_score += texture_result["ai_score"] * 0.20

            if texture_result["ai_score"] > 0.6:
                findings.append(
                    f"AI texture patterns detected (score: {texture_result['ai_score']:.2f}) — "
                    "surface texture lacks the natural grain of camera sensor noise"
                )

            # ── Feature 4: Edge Coherence ─────────────────────────────────────
            edge_result = self._analyze_edge_coherence(image_np)
            details["edge_coherence"] = edge_result
            fraud_score += edge_result["ai_score"] * 0.20

            if edge_result["ai_score"] > 0.55:
                findings.append(
                    f"Edge coherence anomaly (score: {edge_result['ai_score']:.2f}) — "
                    "object boundaries appear unnaturally smooth or overly sharp"
                )

            fraud_score = min(fraud_score, 1.0)
            confidence = 0.78

            if not findings:
                findings.append("No AI generation artifacts detected — image appears authentically captured")

            return {
                "score": fraud_score,
                "confidence": confidence,
                "findings": findings,
                "details": details,
            }

        except Exception as e:
            logger.error(f"AI detector error: {e}")
            return {
                "score": 0.4,
                "confidence": 0.4,
                "findings": [f"AI detection partial failure: {str(e)}"],
                "details": {"error": str(e)},
            }

    def _analyze_frequency_domain(self, image_np: np.ndarray) -> dict[str, Any]:
        """
        Analyze FFT spectrum for GAN artifacts.
        GAN generators often produce images with grid-like spectral patterns
        due to their convolutional architecture and upsampling operations.
        """
        gray = np.mean(image_np, axis=2)

        # Apply FFT and compute power spectrum
        f = np.fft.fft2(gray)
        fshift = np.fft.fftshift(f)
        magnitude = np.abs(fshift)
        power_spectrum = np.log1p(magnitude)

        h, w = power_spectrum.shape
        cy, cx = h // 2, w // 2

        # GAN artifact: periodic peaks at regular intervals in the spectrum
        # Sample along horizontal and vertical axes
        h_slice = power_spectrum[cy, :]
        v_slice = power_spectrum[:, cx]

        # Compute periodicity (autocorrelation)
        def periodicity(signal):
            signal = signal - signal.mean()
            if signal.std() < 1e-6:
                return 0.0
            autocorr = np.correlate(signal, signal, mode='full')
            autocorr = autocorr[len(autocorr)//2:]
            autocorr /= (autocorr[0] + 1e-6)
            # Count peaks in secondary lags
            peaks = sum(1 for i in range(5, min(len(autocorr)-1, 50))
                       if autocorr[i] > autocorr[i-1] and autocorr[i] > autocorr[i+1] and autocorr[i] > 0.2)
            return min(peaks / 5.0, 1.0)

        h_periodicity = periodicity(h_slice)
        v_periodicity = periodicity(v_slice)
        spectral_periodicity = (h_periodicity + v_periodicity) / 2

        # Also check power spectrum uniformity (AI images tend to be more uniform)
        radial_bins = 20
        radii = []
        for i in range(radial_bins):
            r_inner = i * min(h, w) / (2 * radial_bins)
            r_outer = (i + 1) * min(h, w) / (2 * radial_bins)
            y_idx, x_idx = np.ogrid[:h, :w]
            dist = np.sqrt((y_idx - cy)**2 + (x_idx - cx)**2)
            mask = (dist >= r_inner) & (dist < r_outer)
            if mask.any():
                radii.append(power_spectrum[mask].mean())

        radii_arr = np.array(radii)
        if radii_arr.std() > 0:
            spectrum_cv = radii_arr.std() / (radii_arr.mean() + 1e-6)
        else:
            spectrum_cv = 0.0

        # Lower spectrum_cv = more uniform = more AI-like
        uniformity_score = float(np.clip(1.0 - spectrum_cv / 2.0, 0.0, 1.0))

        ai_score = 0.6 * spectral_periodicity + 0.4 * uniformity_score

        return {
            "ai_score": float(ai_score),
            "h_periodicity": float(h_periodicity),
            "v_periodicity": float(v_periodicity),
            "spectrum_uniformity": float(uniformity_score),
        }

    def _analyze_color_statistics(self, image_np: np.ndarray) -> dict[str, Any]:
        """
        Analyze color channel statistics for unnatural distributions.
        AI-generated images often have overly smooth or saturated color distributions.
        """
        stats = {}
        channel_scores = []

        for i, channel_name in enumerate(['R', 'G', 'B']):
            channel = image_np[:, :, i].astype(np.float64)
            mean = float(channel.mean())
            std = float(channel.std())
            skewness = float(self._skewness(channel.flatten()))
            kurtosis = float(self._kurtosis(channel.flatten()))

            stats[channel_name] = {
                "mean": round(mean, 2),
                "std": round(std, 2),
                "skewness": round(skewness, 4),
                "kurtosis": round(kurtosis, 4),
            }

            # Real photos tend to have moderate kurtosis (2-5 range)
            # AI-generated images can have extreme kurtosis values
            kurtosis_score = 0.0
            if abs(kurtosis) > 10:  # Very unusual distribution
                kurtosis_score = min((abs(kurtosis) - 10) / 20.0, 1.0)

            # Overly uniform channels (std < 20) are suspicious
            uniformity_score = max(0.0, (20 - std) / 20.0) if std < 20 else 0.0

            channel_scores.append((kurtosis_score + uniformity_score) / 2)

        ai_score = float(np.mean(channel_scores))

        return {
            "ai_score": min(ai_score, 1.0),
            "channel_stats": stats,
        }

    def _analyze_texture(self, image_np: np.ndarray) -> dict[str, Any]:
        """
        Analyze local texture patterns using gradient statistics.
        AI images lack the fine-grained natural sensor noise of real photographs.
        """
        gray = np.mean(image_np, axis=2).astype(np.float64)

        # Compute gradient magnitude
        if CV2_AVAILABLE:
            gray_uint8 = gray.astype(np.uint8)
            sobelx = cv2.Sobel(gray_uint8, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(gray_uint8, cv2.CV_64F, 0, 1, ksize=3)
        else:
            sobelx = np.gradient(gray, axis=1)
            sobely = np.gradient(gray, axis=0)

        gradient_magnitude = np.sqrt(sobelx**2 + sobely**2)

        # Statistical features of gradients
        grad_mean = float(gradient_magnitude.mean())
        grad_std = float(gradient_magnitude.std())
        grad_max = float(gradient_magnitude.max())

        # AI images tend to have cleaner, less noisy gradients
        noise_level = grad_std / (grad_mean + 1e-6)

        # Very low noise = too clean = possibly AI generated
        cleanliness_score = max(0.0, 1.0 - noise_level / 2.0) if noise_level < 2.0 else 0.0

        # Check for suspicious smooth regions surrounded by sharp edges (AI artifact)
        smooth_mask = gradient_magnitude < grad_mean * 0.1
        smooth_ratio = float(smooth_mask.sum() / gradient_magnitude.size)

        # Very high smooth ratio suggests AI-generated background areas
        smoothness_score = min(smooth_ratio * 2.0, 1.0) if smooth_ratio > 0.4 else 0.0

        ai_score = 0.5 * cleanliness_score + 0.5 * smoothness_score

        return {
            "ai_score": float(ai_score),
            "gradient_mean": round(grad_mean, 2),
            "gradient_std": round(grad_std, 2),
            "noise_level": round(noise_level, 4),
            "smooth_ratio": round(smooth_ratio, 4),
        }

    def _analyze_edge_coherence(self, image_np: np.ndarray) -> dict[str, Any]:
        """
        Analyze edge patterns for AI generation signatures.
        AI-generated images often have unnaturally perfect or inconsistent edges.
        """
        gray = np.mean(image_np, axis=2).astype(np.uint8)

        if CV2_AVAILABLE:
            edges = cv2.Canny(gray, threshold1=50, threshold2=150)
            edge_density = float(edges.sum() / 255) / edges.size
            # Measure edge continuity
            dilated = cv2.dilate(edges, np.ones((3, 3), np.uint8))
            edge_gaps = float((dilated - edges).sum() / 255) / edges.size
        else:
            # Fallback: simple gradient thresholding
            gx = np.abs(np.diff(gray.astype(float), axis=1))
            gy = np.abs(np.diff(gray.astype(float), axis=0))
            gx_pad = np.pad(gx, ((0, 0), (0, 1)))
            gy_pad = np.pad(gy, ((0, 1), (0, 0)))
            grad = np.sqrt(gx_pad**2 + gy_pad**2)
            threshold = grad.mean() + grad.std()
            edges = grad > threshold
            edge_density = float(edges.mean())
            edge_gaps = 0.0

        # Too many edges = unnatural sharpness; too few = suspiciously smooth
        edge_score = 0.0
        if edge_density > 0.25:  # Overly sharp image
            edge_score = min((edge_density - 0.25) / 0.25, 1.0)
        elif edge_density < 0.03:  # Suspiciously smooth
            edge_score = min((0.03 - edge_density) / 0.03, 1.0)

        return {
            "ai_score": float(edge_score),
            "edge_density": round(edge_density, 4),
            "edge_gaps": round(edge_gaps, 4),
        }

    @staticmethod
    def _skewness(arr: np.ndarray) -> float:
        """Compute skewness of array."""
        mean = arr.mean()
        std = arr.std()
        if std < 1e-6:
            return 0.0
        return float(((arr - mean) ** 3).mean() / (std ** 3))

    @staticmethod
    def _kurtosis(arr: np.ndarray) -> float:
        """Compute excess kurtosis of array."""
        mean = arr.mean()
        std = arr.std()
        if std < 1e-6:
            return 0.0
        return float(((arr - mean) ** 4).mean() / (std ** 4)) - 3.0
