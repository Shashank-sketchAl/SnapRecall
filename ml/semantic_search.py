
import json

import numpy as np

from ml.text_embedding import generate_embedding
from database.db import get_screenshots_with_embeddings


# --------------------------------------------------
# Search configuration
# --------------------------------------------------

MIN_SIMILARITY = 0.25
MAX_RESULTS = 5


# --------------------------------------------------
# Semantic search
# --------------------------------------------------

def semantic_search(query, category="All"):

    # Validate query
    if not query or not query.strip():
        return []

    # Generate embedding for search query
    query_embedding = generate_embedding(query)

    if query_embedding is None:
        return []

    # Retrieve screenshots with stored embeddings
    screenshots = get_screenshots_with_embeddings()

    results = []

    # Compare query with every stored screenshot
    for screenshot in screenshots:

        if category != "All" and (screenshot["category"] or "General") != category:
            continue

        try:

            # Convert stored JSON embedding into NumPy vector
            stored_embedding = np.array(
                json.loads(screenshot["embedding"]),
                dtype=np.float32,
            )

            # Calculate cosine similarity
            # Embeddings are normalized, so dot product works
            similarity = float(
                np.dot(query_embedding, stored_embedding)
            )

            # Filter weakly related screenshots
            if similarity < MIN_SIMILARITY:
                continue

            # Convert SQLite row into dictionary
            result = dict(screenshot)

            # Add similarity score
            result["similarity_score"] = round(
                similarity,
                4,
            )

            results.append(result)

        except (
            ValueError,
            TypeError,
            json.JSONDecodeError,
        ) as error:

            print(
                f"Invalid embedding for "
                f"{screenshot['original_name']}: {error}"
            )

    # Sort results from highest to lowest similarity
    results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True,
    )

    # Return only the top 5 results
    return results[:MAX_RESULTS]
