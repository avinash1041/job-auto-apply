import logging
from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
_embedder = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("SentenceTransformer loaded: all-MiniLM-L6-v2")
        except Exception as e:
            logger.warning(f"SentenceTransformer not available: {e}")
    return _embedder


async def embed_text(text: str) -> list[float]:
    model = _get_embedder()
    if model is None:
        return [0.0] * 384  # fallback zero vector
    return model.encode(text).tolist()


async def embed_batch(texts: list[str]) -> list[list[float]]:
    model = _get_embedder()
    if model is None:
        return [[0.0] * 384 for _ in texts]
    return [v.tolist() for v in model.encode(texts)]
