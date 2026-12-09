
from sentence_transformers import SentenceTransformer


# --------------------------------------------------
# Load embedding model once
# --------------------------------------------------

_model = None


def get_model():

    global _model

    if _model is None:

        print("Loading semantic search model...")

        _model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

        print("Embedding model loaded.")

    return _model


# --------------------------------------------------
# Generate text embedding
# --------------------------------------------------

def generate_embedding(text):

    if not text or not text.strip():
        return None

    model = get_model()

    embedding = model.encode(
        text,
        normalize_embeddings=True,
    )

    return embedding
