import numpy as np
import logging
from typing import List, Dict
from app.config import settings

logger = logging.getLogger("intent_iq.embeddings")

class EmbeddingService:
    def __init__(self):
        self.model = None
        self.dimension = settings.VECTOR_DIMENSION
        self._cache: Dict[str, List[float]] = {}

    @property
    def status(self) -> str:
        return "loaded" if self.model is not None else "fallback_mode"

    def load_model(self):
        if self.model is not None:
            return
        try:
            from app.core.onnx_model import OnnxTextModel
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL_NAME} (CPU)")
            self.model = OnnxTextModel(settings.EMBEDDING_MODEL_NAME, max_tokens=256)
            logger.info("Embedding model loaded successfully. Pre-warming model inference engine...")
            self.encode_batch(["Warmup initial vector model query 1", "Warmup initial vector model query 2"])
            logger.info("Embedding model pre-warmed successfully.")
        except Exception as e:
            logger.warning(f"Could not load the embedding model ({e}). Using normalized deterministic hash embeddings fallback.")
            self.model = None


    def encode(self, text: str) -> List[float]:
        if text in self._cache:
            return self._cache[text]

        if self.model:
            res = self.encode_batch([text])[0]
        else:
            # Deterministic fallback vector generator for testing without heavy model downloads
            np.random.seed(abs(hash(text)) % (2**32 - 1))
            vec = np.random.randn(self.dimension).astype(np.float32)
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            res = vec.tolist()

        if len(self._cache) > 2000:
            self._cache.clear()
        self._cache[text] = res
        return res

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        if self.model:
            res = []
            for start in range(0, len(texts), 32):
                tokens, mask = self.model.run(texts[start:start + 32])
                # Average of the real tokens, scaled to length 1: what sentence-transformers does for this model
                vecs = (tokens * mask[:, :, None]).sum(axis=1)
                res.extend((vecs / np.linalg.norm(vecs, axis=1, keepdims=True)).tolist())
            return res
        return [self.encode(t) for t in texts]


embedding_service = EmbeddingService()

