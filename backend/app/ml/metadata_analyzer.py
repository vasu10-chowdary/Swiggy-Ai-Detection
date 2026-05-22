"""
FakeProof AI — Metadata Analyzer
Extracts and analyzes EXIF metadata to detect anomalies:
- Missing or stripped metadata (common in edited/AI-generated images)
- Timestamp inconsistencies
- GPS coordinate anomalies
- Camera make/model mismatches
- Software edit trail detection
"""

import logging
from typing import Any
from pathlib import Path
import struct

logger = logging.getLogger(__name__)

try:
    import piexif
    PIEXIF_AVAILABLE = True
except ImportError:
    PIEXIF_AVAILABLE = False
    logger.warning("piexif not available, using PIL fallback for EXIF")

from PIL import Image, ExifTags


class MetadataAnalyzer:
    """Analyzes image metadata for fraud indicators."""

    # Software tags that indicate post-processing
    EDITING_SOFTWARE = [
        "adobe photoshop", "gimp", "lightroom", "affinity photo",
        "snapseed", "facetune", "meitu", "picsart", "stable diffusion",
        "midjourney", "dall-e", "firefly", "canva"
    ]

    # Known AI generation software signatures
    AI_SOFTWARE_SIGNATURES = [
        "stable diffusion", "midjourney", "dall-e", "dall·e",
        "firefly", "imagen", "generator", "ai generated", "synthetic"
    ]

    def analyze(self, image_path: str) -> dict[str, Any]:
        """
        Extract and analyze EXIF metadata from an image.

        Returns:
            dict with 'score' (0=clean, 1=suspicious), 'confidence',
            'findings' list, and 'details' dict
        """
        findings = []
        fraud_indicators = 0
        total_checks = 6

        try:
            img = Image.open(image_path)
            exif_data = self._extract_exif(img)

            details = {
                "has_exif": bool(exif_data),
                "exif_fields": list(exif_data.keys()) if exif_data else [],
                "raw_exif": {},
            }

            # ── Check 1: Missing EXIF ──────────────────────────────────────────
            if not exif_data:
                findings.append("No EXIF metadata found — commonly stripped from AI-generated or edited images")
                fraud_indicators += 1
                details["exif_status"] = "missing"
            else:
                details["exif_status"] = "present"

                # ── Check 2: Camera make/model ─────────────────────────────────
                make = exif_data.get("Make", "")
                model = exif_data.get("Model", "")
                details["camera_make"] = make
                details["camera_model"] = model

                if not make and not model:
                    findings.append("No camera make/model in metadata — unusual for authentic device photos")
                    fraud_indicators += 0.5

                # ── Check 3: Software editing trail ────────────────────────────
                software = exif_data.get("Software", "").lower()
                details["software"] = software
                matched_editors = [s for s in self.EDITING_SOFTWARE if s in software]
                matched_ai = [s for s in self.AI_SOFTWARE_SIGNATURES if s in software]

                if matched_ai:
                    findings.append(f"AI generation software detected: {', '.join(matched_ai)}")
                    fraud_indicators += 2  # Strong signal
                elif matched_editors:
                    findings.append(f"Image editing software detected: {', '.join(matched_editors)}")
                    fraud_indicators += 0.5

                # ── Check 4: Timestamp consistency ─────────────────────────────
                datetime_original = exif_data.get("DateTimeOriginal", "")
                datetime_digitized = exif_data.get("DateTimeDigitized", "")
                datetime_modified = exif_data.get("DateTime", "")
                details["datetime_original"] = datetime_original
                details["datetime_digitized"] = datetime_digitized
                details["datetime_modified"] = datetime_modified

                if datetime_original and datetime_modified:
                    # Check if modification time is before capture time (impossible)
                    if datetime_modified < datetime_original:
                        findings.append("Modification timestamp is earlier than capture timestamp — metadata tampering detected")
                        fraud_indicators += 1.5

                # ── Check 5: GPS anomaly ───────────────────────────────────────
                gps_info = exif_data.get("GPSInfo")
                details["has_gps"] = bool(gps_info)
                if gps_info:
                    # Check for GPS coordinates of 0,0 (often a placeholder)
                    lat = gps_info.get(2, None)
                    lon = gps_info.get(4, None)
                    if lat == ((0, 1), (0, 1), (0, 1)) and lon == ((0, 1), (0, 1), (0, 1)):
                        findings.append("GPS coordinates are (0,0) — likely a placeholder/spoofed location")
                        fraud_indicators += 0.5

                # ── Check 6: Image dimensions vs EXIF claimed dimensions ────────
                actual_width, actual_height = img.size
                exif_width = exif_data.get("ExifImageWidth") or exif_data.get("ImageWidth")
                exif_height = exif_data.get("ExifImageHeight") or exif_data.get("ImageLength")
                details["actual_dimensions"] = f"{actual_width}x{actual_height}"

                if exif_width and exif_height:
                    if int(exif_width) != actual_width or int(exif_height) != actual_height:
                        findings.append(
                            f"Image dimensions ({actual_width}x{actual_height}) "
                            f"don't match EXIF-declared dimensions ({exif_width}x{exif_height}) "
                            "— indicates cropping or resizing after original capture"
                        )
                        fraud_indicators += 0.75

            # Normalize score
            score = min(fraud_indicators / total_checks, 1.0)
            confidence = 0.85 if exif_data else 0.65  # Higher confidence if we had data to analyze

            if not findings:
                findings.append("Metadata appears normal — no anomalies detected")

            return {
                "score": score,
                "confidence": confidence,
                "findings": findings,
                "details": details,
            }

        except Exception as e:
            logger.error(f"Metadata analysis error: {e}")
            return {
                "score": 0.3,
                "confidence": 0.4,
                "findings": [f"Could not fully analyze metadata: {str(e)}"],
                "details": {"error": str(e)},
            }

    def _extract_exif(self, img: Image.Image) -> dict[str, Any]:
        """Extract EXIF data from PIL Image into a human-readable dict."""
        try:
            raw_exif = img._getexif()
            if not raw_exif:
                return {}

            exif = {}
            for tag_id, value in raw_exif.items():
                tag = ExifTags.TAGS.get(tag_id, str(tag_id))
                if tag == "GPSInfo":
                    gps_data = {}
                    for gps_tag_id, gps_value in value.items():
                        gps_tag = ExifTags.GPSTAGS.get(gps_tag_id, str(gps_tag_id))
                        gps_data[gps_tag_id] = gps_value
                    exif[tag] = gps_data
                else:
                    # Convert bytes to string for JSON serialization
                    if isinstance(value, bytes):
                        try:
                            value = value.decode("utf-8", errors="replace")
                        except Exception:
                            value = str(value)
                    exif[tag] = value

            return exif
        except Exception as e:
            logger.debug(f"EXIF extraction failed: {e}")
            return {}
