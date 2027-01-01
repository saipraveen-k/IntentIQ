import numpy as np
import pytest

from app.config import settings
from app.core.cross_encoder import cross_encoder_service
from app.core.embeddings import embedding_service

TEXTS = ["organic bananas", "Crème fraîche — 200 g", "", "protein bar " * 400, "gluten free vegan snacks"]

def test_embeddings_match_sentence_transformers():
    reference = pytest.importorskip("sentence_transformers").SentenceTransformer(settings.EMBEDDING_MODEL_NAME, device="cpu")
    embedding_service.load_model()
    assert embedding_service.model is not None
    np.testing.assert_allclose(
        embedding_service.encode_batch(TEXTS), reference.encode(TEXTS, normalize_embeddings=True), atol=1e-4
    )

def test_reranking_is_close_to_sentence_transformers():
    reference = pytest.importorskip("sentence_transformers").CrossEncoder(cross_encoder_service.model_name, device="cpu")
    cross_encoder_service.load_model()
    assert cross_encoder_service.is_loaded
    scores = dict(cross_encoder_service.rerank("healthy snack", TEXTS))
    expected = reference.predict([("healthy snack", text) for text in TEXTS])
    assert list(scores) == np.argsort(-expected).tolist()
    np.testing.assert_allclose([scores[i] for i in range(len(TEXTS))], expected, atol=1)
