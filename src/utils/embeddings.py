"""
Embedding Utilities
Sentence-Transformers wrapper for consistent embedding generation.
"""

from functools import lru_cache
from typing import Union

from sentence_transformers import SentenceTransformer

from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load and cache the embedding model (singleton)."""
    settings = get_settings()
    logger.info("loading_embedding_model", model=settings.embedding_model)
    model = SentenceTransformer(settings.embedding_model)
    logger.info("embedding_model_loaded", model=settings.embedding_model, dimension=model.get_sentence_embedding_dimension())
    return model


def generate_embeddings(texts: Union[str, list[str]]) -> list[list[float]]:
    """Generate embeddings for one or more texts."""
    model = get_embedding_model()
    if isinstance(texts, str):
        texts = [texts]
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return embeddings.tolist()


def get_embedding_dimension() -> int:
    """Return the dimension of the embedding model."""
    model = get_embedding_model()
    return model.get_sentence_embedding_dimension()
