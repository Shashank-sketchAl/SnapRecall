
from database.db import (
    initialize_database,
    get_all_screenshots,
    save_category,
)

from ml.category_classifier import classify_screenshot


def categorize_existing_screenshots():

    initialize_database()

    screenshots = get_all_screenshots()

    print(f"Found {len(screenshots)} screenshots.")

    for screenshot in screenshots:

        text = (
            f"{screenshot['original_name']}\n"
            f"{screenshot['extracted_text'] or ''}"
        )

        try:

            category = classify_screenshot(text)

            save_category(
                screenshot["filename"],
                category,
            )

            print(
                f"{screenshot['original_name']} "
                f"-> {category}"
            )

        except Exception as error:

            print(
                f"Failed to categorize "
                f"{screenshot['original_name']}: {error}"
            )

    print("Categorization completed.")


if __name__ == "__main__":
    categorize_existing_screenshots()
