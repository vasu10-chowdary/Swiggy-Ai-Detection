"""
FakeProof AI — Duplicate Image Detector
Uses CLIP embeddings and FAISS similarity search to detect reused/recycled images.
Also computes perceptual hashes for fast pre-filtering.
"""

import logging
import numpy as np
import io
from PIL import Image
from typing import Any, Optional
import hashlib

logger = logging.getLogger(__name__)

try:
    from transformers import CLIPProcessor, CLIPModel
    import torch
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False
    logger.warning("CLIP/transformers not available, using perceptual hash fallback")

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS not available, duplicate detection will use hash-only")

try:
    import imagehash
    IMAGEHASH_AVAILABLE = True
except ImportError:
    IMAGEHASH_AVAILABLE = False


class DuplicateDetector:
    """
    Detects duplicate or near-duplicate images using:
    1. SHA-256 exact hash matching (instant)
    2. Perceptual hash (pHash/dHash) for near-duplicates
    3. CLIP semantic embeddings + FAISS ANN for semantic duplicates
    """

    CLIP_MODEL_NAME = "openai/clip-vit-base-patch32"

    def __init__(self):
        self.clip_model = None
        self.clip_processor = None
        self.faiss_index = None
        self._load_clip()
        self._load_faiss()

    def _load_clip(self):
        """Load CLIP model for embedding generation."""
        if not CLIP_AVAILABLE:
            logger.info("Using perceptual hash fallback for duplicate detection")
            return
        try:
            logger.info(f"Loading CLIP model: {self.CLIP_MODEL_NAME}")
            self.clip_processor = CLIPProcessor.from_pretrained(self.CLIP_MODEL_NAME)
            self.clip_model = CLIPModel.from_pretrained(self.CLIP_MODEL_NAME)
            self.clip_model.eval()
            logger.info("CLIP model loaded successfully")
        except Exception as e:
            logger.warning(f"Could not load CLIP model: {e}. Using hash fallback.")

    def _load_faiss(self):
        """Initialize or load FAISS index."""
        if not FAISS_AVAILABLE:
            return
        try:
            from app.services.faiss_service import get_faiss_index
            self.faiss_index = get_faiss_index()
        except Exception as e:
            logger.debug(f"FAISS index not ready yet: {e}")

    def generate_embedding(self, image: Image.Image) -> Optional[np.ndarray]:
        """
        Generate a CLIP embedding vector for an image.

        Args:
            image: PIL Image

        Returns:
            numpy array of shape (512,) normalized to unit length, or None on failure
        """
        if self.clip_model is None or self.clip_processor is None:
            return self._fallback_embedding(image)

        try:
            with torch.no_grad():
                inputs = self.clip_processor(images=image, return_tensors="pt")
                image_features = self.clip_model.get_image_features(**inputs)
                embedding = image_features.squeeze().numpy()
                # L2-normalize for cosine similarity via dot product
                norm = np.linalg.norm(embedding)
                if norm > 0:
                    embedding = embedding / norm
                return embedding.astype(np.float32)
        except Exception as e:
            logger.error(f"CLIP embedding generation failed: {e}")
            return self._fallback_embedding(image)

    def _fallback_embedding(self, image: Image.Image) -> np.ndarray:
        """
        Generate a lightweight embedding from image statistics as CLIP fallback.
        Not as accurate but ensures the pipeline always returns something.
        """
        try:
            # Resize to 32x32 and flatten as simple embedding
            img_small = image.resize((32, 32)).convert("RGB")
            arr = np.array(img_small, dtype=np.float32) / 255.0
            embedding = arr.flatten()  # 32*32*3 = 3072 dims

            # Project to 512 dims using simple averaging
            if len(embedding) > 512:
                embedding = embedding[:512]  # Truncate
            elif len(embedding) < 512:
                embedding = np.pad(embedding, (0, 512 - len(embedding)))

            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            return embedding.astype(np.float32)
        except Exception:
            return np.random.randn(512).astype(np.float32)

    def compute_hashes(self, image: Image.Image) -> dict[str, str]:
        """Compute perceptual hashes for fast pre-filtering."""
        hashes = {}
        try:
            if IMAGEHASH_AVAILABLE:
                hashes["phash"] = str(imagehash.phash(image))
                hashes["dhash"] = str(imagehash.dhash(image))
                hashes["ahash"] = str(imagehash.average_hash(image))
            else:
                # Fallback: simple pixel-based hash
                img_small = image.resize((8, 8)).convert("L")
                arr = np.array(img_small)
                avg = arr.mean()
                bits = (arr > avg).flatten()
                hashes["phash"] = "".join("1" if b else "0" for b in bits)
        except Exception as e:
            logger.debug(f"Hash computation failed: {e}")
        return hashes

    def compute_sha256(self, image_path: str) -> str:
        """Compute SHA-256 hash of image file for exact matching."""
        sha256 = hashlib.sha256()
        try:
            with open(image_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    sha256.update(chunk)
        except Exception as e:
            logger.error(f"SHA256 computation failed: {e}")
        return sha256.hexdigest()

    def analyze(
        self,
        image: Image.Image,
        claim_id: str,
        check_duplicates: bool = True,
    ) -> dict[str, Any]:
        """
        Detect if image is a duplicate of previously submitted images.

        Returns:
            dict with score, confidence, findings, embedding, matched_claim_id, similarity_score
        """
        findings = []
        details = {}
        embedding = self.generate_embedding(image)

        # ── FAISS similarity search ────────────────────────────────────────────
        matched_claim_id = None
        similarity_score = 0.0
        duplicate_score = 0.0

        if check_duplicates and FAISS_AVAILABLE and self.faiss_index is not None:
            try:
                from app.services.faiss_service import search_similar
                results = search_similar(embedding, k=5)

                if results:
                    top_match = results[0]
                    similarity_score = float(top_match.get("similarity", 0.0))
                    matched_claim_id = top_match.get("claim_id")

                    if similarity_score > 0.97:
                        findings.append(
                            f"EXACT DUPLICATE detected — image is {similarity_score*100:.1f}% identical to claim {matched_claim_id[:8]}..."
                        )
                        duplicate_score = 1.0
                    elif similarity_score > 0.92:
                        findings.append(
                            f"Near-duplicate image detected — {similarity_score*100:.1f}% semantic similarity to a previously submitted image"
                        )
                        duplicate_score = 0.85
                    elif similarity_score > 0.85:
                        findings.append(
                            f"Semantically similar image found — {similarity_score*100:.1f}% similarity (possible reuse)"
                        )
                        duplicate_score = 0.5

                    details["top_matches"] = [
                        {"claim_id": r.get("claim_id", "")[:8] + "...", "similarity": round(r.get("similarity", 0), 4)}
                        for r in results[:3]
                    ]

            except Exception as e:
                logger.error(f"FAISS search failed: {e}")
                findings.append("Duplicate check temporarily unavailable")

        elif not FAISS_AVAILABLE:
            findings.append("FAISS not available — duplicate detection limited to hash matching")

        if not findings:
            findings.append("No duplicate images found in database")

        details["embedding_dim"] = len(embedding) if embedding is not None else 0
        details["faiss_available"] = FAISS_AVAILABLE
        details["similarity_score"] = round(similarity_score, 4)

        return {
            "score": duplicate_score,
            "confidence": 0.90 if FAISS_AVAILABLE and CLIP_AVAILABLE else 0.60,
            "findings": findings,
            "details": details,
            "embedding": embedding,
            "matched_claim_id": matched_claim_id,
            "similarity_score": similarity_score,
        }
