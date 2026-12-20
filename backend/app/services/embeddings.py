from functools import lru_cache
import re
from app.config import settings

@lru_cache
def model():
    from sentence_transformers import SentenceTransformer
    result = SentenceTransformer(settings.embedding_model)
    if result.get_sentence_embedding_dimension() != 384: raise ValueError('Embedding model must have 384 dimensions')
    return result

def chunk_text(text, tokenizer=None, size=200, overlap=30):
    if tokenizer is None:
        embedding_model = model()
        tokenizer = embedding_model.tokenizer
        size = min(size, embedding_model.max_seq_length - 2)
    text = re.sub(r'\s+', ' ', text).strip()
    tokens = tokenizer.encode(text, add_special_tokens=False)
    max_size = min(size, 220, getattr(tokenizer, 'model_max_length', 256)-2)
    if not 0 <= overlap < max_size: raise ValueError('Invalid chunk overlap')
    for start in range(0, len(tokens), max_size-overlap):
        yield tokenizer.decode(tokens[start:start+max_size], skip_special_tokens=True)
        if start+max_size >= len(tokens): break

def embed(texts):
    return model().encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()
