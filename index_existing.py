
from database.db import (
    initialize_database,
    get_all_screenshots,
    save_embedding,
)

from ml.text_embedding import generate_embedding


# --------------------------------------------------
# Generate embeddings for existing screenshots
# --------------------------------------------------

def index_existing_screenshots():

    initialize_database()

    screenshots = get_all_screenshots()

    print(f"Found {len(screenshots)} screenshots.")

    for screenshot in screenshots:

        filename = screenshot["filename"]
        original_name = screenshot["original_name"]

        extracted_text = (
            screenshot["extracted_text"] or ""
        )

        embedding_text = (
            f"{original_name}\n{extracted_text}"
        )

        try:

            embedding = generate_embedding(
                embedding_text
            )

            if embedding is not None:

                save_embedding(
                    filename,
                    embedding.tolist(),
                )

                print(f"Indexed: {original_name}")

            else:
                print(
                    f"Skipped empty text: {original_name}"
                )

        except Exception as error:

            print(
                f"Failed to index {original_name}: {error}"
            )

    print("Indexing completed.")


# --------------------------------------------------
# Run script
# --------------------------------------------------

if __name__ == "__main__":
    index_existing_screenshots()
