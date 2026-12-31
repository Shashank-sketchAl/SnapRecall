
from ml.text_embedding import generate_embedding


CATEGORY_DESCRIPTIONS = {
    "Programming": (
        "Programming code, Python, Java, software errors, "
        "debugging, algorithms, and technical coding notes"
    ),
    "Study": (
        "College study notes, exam preparation, syllabus, "
        "revision material, lectures, and academic learning"
    ),
    "Career": (
        "Resume, job applications, interview preparation, "
        "career advice, internships, and placement information"
    ),
    "Projects": (
        "Software projects, project ideas, app development, "
        "system architecture, GitHub, and development plans"
    ),
    "General": (
        "Other screenshots, personal information, "
        "miscellaneous content, and topics not covered above"
    ),
}


# Below this similarity, a screenshot goes to General
MIN_CATEGORY_SCORE = 0.25

_category_embeddings = None


def get_category_embeddings():

    global _category_embeddings

    if _category_embeddings is None:

        _category_embeddings = {}

        for category, description in CATEGORY_DESCRIPTIONS.items():

            embedding = generate_embedding(description)

            if embedding is not None:
                _category_embeddings[category] = embedding

    return _category_embeddings


def classify_screenshot(text):

    if not text or not text.strip():
        return "General"

    screenshot_embedding = generate_embedding(text)

    if screenshot_embedding is None:
        return "General"

    best_category = "General"
    best_score = MIN_CATEGORY_SCORE

    for category, category_embedding in get_category_embeddings().items():

        # General is the fallback, so it does not compete
        if category == "General":
            continue

        score = float(screenshot_embedding @ category_embedding)

        if score >= best_score:
            best_score = score
            best_category = category

    return best_category
