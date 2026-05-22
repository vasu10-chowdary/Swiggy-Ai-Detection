"""
FakeProof AI — FAISS Vector Index Service
Manages the FAISS index for image embedding storage and similarity search.
Persists index to disk and loads it on startup.
"""

import logging
import os
import json
import numpy as np
from typing import Optional
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS not installed — duplicate detection will be limited")

# ── Index file paths ───────────────────────────────────────────────────────────
INDEX_FILE = os.path.join(settings.FAISS_INDEX_PATH, "image_index.faiss")
METADATA_FILE = os.path.join(settings.FAISS_INDEX_PATH, "index_metadata.json")

# In-memory metadata: maps FAISS index position → claim_id
_index_metadata: dict[int, str] = {}
_faiss_index = None


def _load_or_create_index():
    """Load existing FAISS index from disk or create a new one."""
    global _faiss_index, _index_metadata

    if not FAISS_AVAILABLE:
        return None

    os.makedirs(settings.FAISS_INDEX_PATH, exist_ok=True)

    if os.path.exists(INDEX_FILE):
        try:
            _faiss_index = faiss.read_index(INDEX_FILE)
            with open(METADATA_FILE, "r") as f:
                raw = json.load(f)
                _index_metadata = {int(k): v for k, v in raw.items()}
            logger.info(f"Loaded FAISS index with {_faiss_index.ntotal} embeddings")
        except Exception as e:
            logger.warning(f"Could not load existing FAISS index: {e}. Creating new index.")
            _faiss_index = faiss.IndexFlatIP(settings.FAISS_EMBEDDING_DIM)
            _index_metadata = {}
    else:
        # IndexFlatIP = Inner Product (cosine similarity for normalized vectors)
        _faiss_index = faiss.IndexFlatIP(settings.FAISS_EMBEDDING_DIM)
        _index_metadata = {}
        logger.info(f"Created new FAISS index (dim={settings.FAISS_EMBEDDING_DIM})")

    return _faiss_index


def get_faiss_index():
    """Get or initialize the FAISS index."""
    global _faiss_index
    if _faiss_index is None:
        _load_or_create_index()
    return _faiss_index


def add_embedding(claim_id: str, embedding: np.ndarray) -> int:
    """
    Add an image embedding to the FAISS index.

    Args:
        claim_id: UUID string of the claim
        embedding: numpy array of shape (512,), must be L2-normalized

    Returns:
        Index position of the added embedding
    """
    if not FAISS_AVAILABLE or _faiss_index is None:
        return -1

    try:
        # Ensure correct shape and dtype
        emb = embedding.astype(np.float32).reshape(1, -1)

        # Verify normalization
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm

        index_id = _faiss_index.ntotal
        _faiss_index.add(emb)
        _index_metadata[index_id] = claim_id

        # Persist to disk
        _save_index()

        logger.debug(f"Added embedding for claim {claim_id} at index {index_id}")
        return index_id

    except Exception as e:
        logger.error(f"Failed to add embedding to FAISS: {e}")
        return -1


def search_similar(embedding: np.ndarray, k: int = 5) -> list[dict]:
    """
    Search for similar images in the FAISS index.

    Args:
        embedding: Query embedding, shape (512,)
        k: Number of nearest neighbors to return

    Returns:
        List of dicts with 'claim_id' and 'similarity' (cosine similarity 0-1)
    """
    global _faiss_index

    if not FAISS_AVAILABLE:
        return []

    index = get_faiss_index()
    if index is None or index.ntotal == 0:
        return []

    try:
        emb = embedding.astype(np.float32).reshape(1, -1)
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm

        actual_k = min(k, index.ntotal)
        distances, indices = index.search(emb, actual_k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:  # Invalid index
                continue
            claim_id = _index_metadata.get(int(idx), "unknown")
            # For IndexFlatIP with normalized vectors, distance = cosine similarity
            similarity = float(np.clip(dist, -1.0, 1.0))
            results.append({
                "claim_id": claim_id,
                "similarity": similarity,
                "faiss_index_id": int(idx),
            })

        return sorted(results, key=lambda x: x["similarity"], reverse=True)

    except Exception as e:
        logger.error(f"FAISS search failed: {e}")
        return []


def _save_index():
    """Persist FAISS index and metadata to disk."""
    if not FAISS_AVAILABLE or _faiss_index is None:
        return
    try:
        faiss.write_index(_faiss_index, INDEX_FILE)
        with open(METADATA_FILE, "w") as f:
            json.dump({str(k): v for k, v in _index_metadata.items()}, f)
    except Exception as e:
        logger.error(f"Failed to save FAISS index: {e}")


def get_index_stats() -> dict:
    """Return statistics about the current FAISS index."""
    if not FAISS_AVAILABLE:
        return {"available": False}

    index = get_faiss_index()
    return {
        "available": True,
        "total_embeddings": index.ntotal if index else 0,
        "embedding_dim": settings.FAISS_EMBEDDING_DIM,
        "index_file": INDEX_FILE,
        "metadata_count": len(_index_metadata),
    }
