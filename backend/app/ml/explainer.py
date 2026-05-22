"""
FakeProof AI — Explainability Engine
Generates:
- Plain-language explanations of why an image was flagged
- Grad-CAM style saliency heatmap overlaid on the original image
- Annotated anomaly regions with labels
"""

import logging
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from typing import Any, Optional
from pathlib import Path
import uuid

from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False


class ExplainabilityEngine:
    """
    Generates human-readable explanations and visual heatmaps for fraud detections.
    Uses gradient-based saliency (approximated without requiring a full CNN)
    and annotates suspicious image regions.
    """

    RISK_COLORS = {
        "low": (0, 200, 100),       # Green
        "medium": (255, 165, 0),    # Orange
        "high": (255, 80, 0),       # Red-orange
        "critical": (220, 0, 50),   # Red
    }

    def explain(
        self,
        image: Image.Image,
        image_path: str,
        claim_id: str,
        scores: dict[str, Any],
        detector_scores: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Generate explanation text, heatmap, and annotated regions.

        Returns:
            dict with 'text', 'heatmap_path', 'anomaly_regions'
        """
        explanation_text = self._generate_explanation_text(scores, detector_scores)
        anomaly_regions = self._identify_anomaly_regions(
            np.array(image), detector_scores, scores["risk_level"]
        )
        heatmap_path = self._generate_heatmap(
            image, image_path, claim_id, scores, anomaly_regions
        )

        return {
            "text": explanation_text,
            "heatmap_path": heatmap_path,
            "anomaly_regions": anomaly_regions,
        }

    def _generate_explanation_text(
        self,
        scores: dict[str, Any],
        detector_scores: dict[str, dict[str, Any]],
    ) -> str:
        """Generate a plain-language explanation of the analysis results."""
        trust = scores["trust_score"]
        fraud_pct = scores["fraud_probability"] * 100
        risk = scores["risk_level"]

        # Collect the most significant findings
        all_findings = []
        for detector_name, result in detector_scores.items():
            detector_score = result.get("score", 0.0)
            findings = result.get("findings", [])
            if detector_score > 0.3 and findings:
                # Only include findings from detectors that flagged something
                for finding in findings[:2]:  # Max 2 per detector
                    if "no " not in finding.lower() and "not " not in finding.lower():
                        all_findings.append(finding)

        # Build explanation
        if risk == "low" and fraud_pct < 20:
            verdict = "✅ This image appears AUTHENTIC"
            summary = f"Trust Score: {trust:.0f}/100. No significant fraud indicators detected."
        elif risk == "medium":
            verdict = "⚠️ This image shows SUSPICIOUS characteristics"
            summary = f"Trust Score: {trust:.0f}/100. Fraud Probability: {fraud_pct:.1f}%. Requires manual review."
        elif risk == "high":
            verdict = "🚨 This image is LIKELY FRAUDULENT"
            summary = f"Trust Score: {trust:.0f}/100. Fraud Probability: {fraud_pct:.1f}%. Multiple fraud indicators detected."
        else:  # critical
            verdict = "🔴 CRITICAL: This image is ALMOST CERTAINLY FRAUDULENT"
            summary = f"Trust Score: {trust:.0f}/100. Fraud Probability: {fraud_pct:.1f}%. Immediate action required."

        # Specific findings section
        if all_findings:
            findings_text = "\n".join(f"• {f}" for f in all_findings[:6])
            explanation = f"{verdict}\n\n{summary}\n\nDetection Evidence:\n{findings_text}"
        else:
            explanation = f"{verdict}\n\n{summary}"

        # Add probabilities breakdown
        ai_pct = scores.get("ai_generated_probability", 0) * 100
        dup_pct = scores.get("duplicate_probability", 0) * 100
        manip_pct = scores.get("manipulation_probability", 0) * 100

        breakdown = (
            f"\n\nScore Breakdown:\n"
            f"• AI Generation Likelihood: {ai_pct:.1f}%\n"
            f"• Duplicate/Reuse Likelihood: {dup_pct:.1f}%\n"
            f"• Manipulation Likelihood: {manip_pct:.1f}%\n"
            f"• Overall Confidence: {scores.get('confidence', 0)*100:.0f}%"
        )

        return explanation + breakdown

    def _identify_anomaly_regions(
        self,
        image_np: np.ndarray,
        detector_scores: dict[str, dict[str, Any]],
        risk_level: str,
    ) -> list[dict[str, Any]]:
        """
        Identify specific regions of the image that are anomalous.
        Uses gradient-based saliency approximation.
        """
        regions = []
        h, w = image_np.shape[:2]

        # Generate a simple saliency map based on local variance differences
        gray = np.mean(image_np, axis=2).astype(np.float64)

        # Divide into grid and find high-anomaly cells
        grid_size = 8
        cell_h, cell_w = h // grid_size, w // grid_size

        if cell_h < 8 or cell_w < 8:
            return regions

        cell_scores = []
        for i in range(grid_size):
            for j in range(grid_size):
                cell = gray[i*cell_h:(i+1)*cell_h, j*cell_w:(j+1)*cell_w]
                # High local variance = potentially anomalous region
                cell_score = float(cell.var() / (gray.var() + 1e-6))
                cell_scores.append((i, j, cell_score))

        # Find top anomalous cells
        cell_scores.sort(key=lambda x: x[2], reverse=True)

        # Add top regions based on risk level
        num_regions = {"low": 0, "medium": 1, "high": 2, "critical": 3}.get(risk_level, 1)

        for i, j, score in cell_scores[:num_regions]:
            if score > 0.5:
                regions.append({
                    "x": j * cell_w,
                    "y": i * cell_h,
                    "width": cell_w,
                    "height": cell_h,
                    "label": "Suspicious Region",
                    "confidence": float(min(score / 2.0, 1.0)),
                    "severity": risk_level,
                })

        return regions

    def _generate_heatmap(
        self,
        image: Image.Image,
        image_path: str,
        claim_id: str,
        scores: dict[str, Any],
        anomaly_regions: list[dict[str, Any]],
    ) -> Optional[str]:
        """
        Generate a visual heatmap overlay on the original image.
        Uses a pseudo Grad-CAM approach based on local statistics.
        """
        try:
            # Convert to RGBA for compositing
            base = image.convert("RGBA").resize((512, 512), Image.LANCZOS)
            w, h = base.size
            img_np = np.array(base)[:, :, :3]

            # Build heatmap from local variance (proxy for anomaly score)
            gray = np.mean(img_np, axis=2)
            heatmap = np.zeros((h, w), dtype=np.float32)

            # Compute local variance map
            kernel_size = 32
            stride = 8
            for y in range(0, h - kernel_size, stride):
                for x in range(0, w - kernel_size, stride):
                    patch = gray[y:y+kernel_size, x:x+kernel_size]
                    variance = patch.var()
                    heatmap[y:y+kernel_size, x:x+kernel_size] = np.maximum(
                        heatmap[y:y+kernel_size, x:x+kernel_size], variance
                    )

            # Normalize heatmap
            if heatmap.max() > 0:
                heatmap = (heatmap - heatmap.min()) / (heatmap.max() - heatmap.min())

            # Scale by fraud probability
            fraud_scale = float(scores["fraud_probability"])
            heatmap = heatmap * fraud_scale

            # Apply colormap (red=high fraud, green=low fraud)
            heatmap_colored = self._apply_colormap(heatmap)

            # Blend with original image
            alpha = 0.45
            blended = (1 - alpha) * img_np + alpha * heatmap_colored
            blended = np.clip(blended, 0, 255).astype(np.uint8)

            result_img = Image.fromarray(blended)

            # Draw anomaly region bounding boxes
            if anomaly_regions:
                draw = ImageDraw.Draw(result_img)
                risk_color = self.RISK_COLORS.get(scores["risk_level"], (255, 165, 0))
                outline_color = f"#{risk_color[0]:02x}{risk_color[1]:02x}{risk_color[2]:02x}"

                scale_x = w / image.width
                scale_y = h / image.height

                for region in anomaly_regions:
                    x = int(region["x"] * scale_x)
                    y = int(region["y"] * scale_y)
                    rw = int(region["width"] * scale_x)
                    rh = int(region["height"] * scale_y)

                    # Draw rectangle
                    draw.rectangle([x, y, x+rw, y+rh], outline=outline_color, width=3)
                    draw.text(
                        (x + 4, y + 4),
                        f"{region['label']} ({region['confidence']*100:.0f}%)",
                        fill=outline_color,
                    )

            # Add score overlay
            draw = ImageDraw.Draw(result_img)
            trust = scores["trust_score"]
            risk = scores["risk_level"].upper()
            risk_color = self.RISK_COLORS.get(scores["risk_level"], (255, 165, 0))
            text_color = f"#{risk_color[0]:02x}{risk_color[1]:02x}{risk_color[2]:02x}"

            draw.rectangle([0, h - 35, w, h], fill=(0, 0, 0, 200))
            draw.text((8, h - 28), f"Trust: {trust:.0f}/100  |  Risk: {risk}", fill=text_color)

            # Save heatmap
            heatmap_filename = f"heatmap_{claim_id}.png"
            heatmap_path = os.path.join(settings.HEATMAP_DIR, heatmap_filename)
            result_img.save(heatmap_path, "PNG", optimize=True)

            logger.info(f"Heatmap saved: {heatmap_path}")
            return heatmap_path

        except Exception as e:
            logger.error(f"Heatmap generation failed: {e}")
            return None

    def _apply_colormap(self, heatmap: np.ndarray) -> np.ndarray:
        """
        Apply a thermal colormap to a 0-1 normalized heatmap.
        Low values → blue, medium → yellow, high → red.
        """
        h, w = heatmap.shape
        colored = np.zeros((h, w, 3), dtype=np.float32)

        # Red channel: increases from 0.5 to 1.0
        colored[:, :, 0] = np.clip(heatmap * 2, 0, 1) * 255

        # Green channel: peaks at 0.5
        colored[:, :, 1] = np.clip(1 - np.abs(heatmap - 0.5) * 2, 0, 1) * 200

        # Blue channel: high at low values
        colored[:, :, 2] = np.clip((1 - heatmap) * 1.5, 0, 1) * 100

        return colored
