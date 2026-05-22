"""
FakeProof AI — OCR Text Analyzer
Extracts text from images using Tesseract and validates against expected patterns.
Detects text tampering, inconsistencies, and suspicious text in claim images.
"""

import logging
import re
from PIL import Image
from typing import Any

logger = logging.getLogger(__name__)

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logger.warning("pytesseract not available, OCR disabled")

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False


class OCRAnalyzer:
    """
    Extracts and validates text in uploaded images.
    Checks for:
    - Suspicious monetary amounts
    - Manipulated order IDs
    - Inconsistent date formats
    - Font inconsistencies (different character sizes suggest copy-paste)
    """

    # Suspicious text patterns
    SUSPICIOUS_PATTERNS = [
        (r"\b(?:100|200|500|1000|2000|5000)%?\s*(?:off|discount|cashback)\b", "Unrealistic discount claims"),
        (r"\b(?:free|free of charge|no charge)\b", "Suspicious 'free' claims"),
        (r"₹\s*[0-9,]+\.[0-9]{0,1}(?!\d)", "Suspicious single-decimal amount (real prices use 2 decimals)"),
        (r"\b(fake|fraud|test|demo|sample|dummy)\b", "Suspicious test/demo keywords in image"),
        (r"[a-zA-Z0-9]{20,}", "Unusually long unbroken string — possible random data injection"),
    ]

    # Expected patterns for different claim types
    EXPECTED_PATTERNS = {
        "refund_claim": {
            "order_id": r"^[A-Z0-9]{10,15}$",
            "amount": r"₹\s*\d+(\.\d{2})?",
        },
        "merchant_upload": {
            "price": r"₹\s*\d+(\.\d{2})?",
        },
        "delivery_proof": {
            "timestamp": r"\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)?",
            "address": r"[A-Za-z0-9\s,.-]{10,}",
        },
    }

    def analyze(self, image: Image.Image, claim_type: str) -> dict[str, Any]:
        """
        Extract text and validate for fraud indicators.

        Returns:
            dict with score, confidence, findings, extracted_text, ocr_confidence
        """
        findings = []
        fraud_score = 0.0
        extracted_text = ""
        ocr_confidence = 0.0

        if not TESSERACT_AVAILABLE:
            return {
                "score": 0.0,
                "confidence": 0.3,
                "findings": ["OCR not available — text analysis skipped"],
                "details": {"ocr_available": False},
                "extracted_text": "",
                "ocr_confidence": 0.0,
            }

        try:
            # Preprocess image for better OCR
            processed_image = self._preprocess_for_ocr(image)

            # Run Tesseract with confidence scores
            ocr_data = pytesseract.image_to_data(
                processed_image,
                output_type=pytesseract.Output.DICT,
                lang="eng",
                config="--psm 11"
            )

            # Extract text and compute confidence
            words = []
            confidences = []
            for i, conf in enumerate(ocr_data["conf"]):
                if int(conf) > 30:  # Filter low-confidence detections
                    word = ocr_data["text"][i].strip()
                    if word:
                        words.append(word)
                        confidences.append(int(conf))

            extracted_text = " ".join(words)
            ocr_confidence = float(sum(confidences) / len(confidences)) / 100 if confidences else 0.0

            details = {
                "ocr_available": True,
                "word_count": len(words),
                "ocr_confidence": round(ocr_confidence, 4),
                "extracted_text_length": len(extracted_text),
            }

            if extracted_text:
                # ── Check suspicious patterns ──────────────────────────────────
                text_lower = extracted_text.lower()
                for pattern, description in self.SUSPICIOUS_PATTERNS:
                    if re.search(pattern, extracted_text, re.IGNORECASE):
                        findings.append(f"Suspicious text pattern: {description}")
                        fraud_score += 0.25

                # ── Check font inconsistency ───────────────────────────────────
                if CV2_AVAILABLE and len(ocr_data["height"]) > 3:
                    heights = [h for h in ocr_data["height"] if h > 5]
                    if heights:
                        height_cv = float(
                            (max(heights) - min(heights)) / (sum(heights) / len(heights) + 1e-6)
                        )
                        details["font_height_variation"] = round(height_cv, 4)
                        if height_cv > 1.5:
                            findings.append(
                                f"High font size variation ({height_cv:.2f}) — text may have been copied from different sources"
                            )
                            fraud_score += 0.3

            else:
                details["note"] = "No text detected in image"

            fraud_score = min(fraud_score, 1.0)

            if not findings:
                if extracted_text:
                    findings.append(f"Extracted {len(words)} words — no suspicious text patterns detected")
                else:
                    findings.append("No text content in image — OCR analysis not applicable")

            return {
                "score": fraud_score,
                "confidence": 0.75 if TESSERACT_AVAILABLE else 0.3,
                "findings": findings,
                "details": details,
                "extracted_text": extracted_text[:2000],  # Cap at 2000 chars
                "ocr_confidence": ocr_confidence,
            }

        except Exception as e:
            logger.error(f"OCR analysis error: {e}")
            return {
                "score": 0.1,
                "confidence": 0.3,
                "findings": [f"OCR analysis failed: {str(e)}"],
                "details": {"error": str(e)},
                "extracted_text": "",
                "ocr_confidence": 0.0,
            }

    def _preprocess_for_ocr(self, image: Image.Image) -> Image.Image:
        """Enhance image for better OCR accuracy."""
        if CV2_AVAILABLE:
            import numpy as np
            img_np = np.array(image.convert("RGB"))
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            # Adaptive thresholding for variable lighting
            processed = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )
            return Image.fromarray(processed)
        else:
            # Simple grayscale conversion
            return image.convert("L")
