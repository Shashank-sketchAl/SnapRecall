
import hmac
import os
import secrets
import uuid

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
    session,
    abort,
    Response,
)
from PIL import Image

from ml.ocr_engine import extract_text
from ml.text_embedding import generate_embedding
from ml.semantic_search import semantic_search
from ml.category_classifier import classify_screenshot

from database.db import (
    initialize_database,
    add_screenshot,
    get_all_screenshots,
    get_screenshot_by_id,
    delete_screenshot,
    search_screenshots,
    save_embedding,
    update_screenshot_category,
)


app = Flask(__name__)

# Random per run unless SECRET_KEY is set. Never a public default.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "uploads",
    "screenshots"
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}
MAX_PIXELS = 40_000_000
PASSWORD = os.environ.get("SNAPRECALL_PASSWORD")

CATEGORIES = {
    "All",
    "Programming",
    "Study",
    "Career",
    "Projects",
    "General",
}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# Reject other Host headers (blocks DNS rebinding). Needs Flask 3.1+.
app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1"]
app.config["SESSION_COOKIE_SAMESITE"] = "Strict"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def protect_request():
    if PASSWORD:
        auth = request.authorization
        given = (auth.password or "") if auth else ""
        if not hmac.compare_digest(given.encode(), PASSWORD.encode()):
            return Response(
                "Login required.", 401,
                {"WWW-Authenticate": 'Basic realm="SnapRecall"'},
            )

    if request.method == "POST":
        sent = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            abort(400, "Invalid or missing CSRF token. Reload the page.")


@app.after_request
def security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


def is_real_image(stream):
    """Check the file content, not only its name."""
    try:
        with Image.open(stream) as image:
            if image.format not in ALLOWED_FORMATS:
                return False
            if image.width * image.height > MAX_PIXELS:
                return False
            image.verify()
        return True
    except Exception:
        return False
    finally:
        stream.seek(0)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==========================
# Home and Search
# ==========================

@app.route("/")
def home():

    query = request.args.get("q", "").strip()
    mode = request.args.get("mode", "keyword")
    category = request.args.get("category", "All")

    if mode not in {"keyword", "semantic"}:
        mode = "keyword"

    if category not in CATEGORIES:
        category = "All"

    # Search screenshots
    if query and mode == "semantic":
        screenshots = semantic_search(query, category)

    elif query:
        screenshots = search_screenshots(query)

    else:
        screenshots = get_all_screenshots()

    # Apply category filtering
    if category != "All":
        screenshots = [
            screenshot
            for screenshot in screenshots
            if (screenshot["category"] or "General") == category
        ]

    return render_template(
        "index.html",
        screenshots=screenshots,
        query=query,
        mode=mode,
        category=category,
        categories=sorted(CATEGORIES - {"All"}),
    )


# ==========================
# Upload Screenshot
# ==========================

@app.route("/upload", methods=["POST"])
def upload_screenshot():

    if "screenshot" not in request.files:
        flash("No file selected.")
        return redirect(url_for("home"))

    file = request.files["screenshot"]

    if file.filename == "":
        flash("Please select a screenshot.")
        return redirect(url_for("home"))

    if not allowed_file(file.filename):
        flash("Unsupported file type. Please upload PNG, JPG, JPEG or WEBP.")
        return redirect(url_for("home"))

    if not is_real_image(file.stream):
        flash("That file is not a valid image, or it is too large.")
        return redirect(url_for("home"))

    # Display name only. The name on disk is random, so non-English
    # names can be kept safely (Jinja escapes them).
    original_name = os.path.basename(file.filename.replace("\\", "/"))[-200:]

    extension = file.filename.rsplit(".", 1)[1].lower()
    unique_filename = f"{uuid.uuid4().hex}.{extension}"

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        unique_filename
    )

    file.save(file_path)

    # OCR
    try:
        extracted_text = extract_text(file_path)
        ocr_status = "completed"

    except Exception as error:
        print(f"OCR error: {error}")
        extracted_text = ""
        ocr_status = "failed"

    # Automatic category classification
    classification_text = f"{original_name}\n{extracted_text}"

    try:
        category = classify_screenshot(classification_text)

        if category not in CATEGORIES - {"All"}:
            category = "General"

    except Exception as error:
        print(f"Category classification error: {error}")
        category = "General"

    # Save screenshot in database
    add_screenshot(
        unique_filename,
        original_name,
        extracted_text,
        ocr_status,
        category
    )

    # Generate semantic embedding
    try:
        embedding_text = f"{original_name}\n{extracted_text}"
        embedding = generate_embedding(embedding_text)

        if embedding is not None:
            save_embedding(
                unique_filename,
                embedding.tolist()
            )

    except Exception as error:
        print(f"Embedding generation error: {error}")

    flash(
        f"Screenshot uploaded successfully! Category: {category}"
    )

    return redirect(url_for("home"))


# ==========================
# Manual Category Update
# ==========================

@app.route("/update-category/<int:image_id>", methods=["POST"])
def update_category(image_id):

    new_category = request.form.get("category", "").strip()

    allowed_categories = CATEGORIES - {"All"}

    # Validate submitted category
    if new_category not in allowed_categories:
        flash("Invalid category selected.")
        return redirect(url_for("home"))

    # Check whether screenshot exists
    screenshot = get_screenshot_by_id(image_id)

    if not screenshot:
        flash("Screenshot not found.")
        return redirect(url_for("home"))

    # Update category in database
    updated = update_screenshot_category(
        image_id,
        new_category
    )

    if updated:
        flash(
            f"Category successfully changed to {new_category}."
        )
    else:
        flash("Unable to update category.")

    return redirect(url_for("home"))


# ==========================
# Display Uploaded Images
# ==========================

@app.route("/images/<filename>")
def uploaded_file(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# ==========================
# Delete Screenshot
# ==========================

@app.route("/delete/<int:image_id>", methods=["POST"])
def delete_image(image_id):

    screenshot = get_screenshot_by_id(image_id)

    if screenshot:

        filename = screenshot["filename"]

        file_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        if os.path.exists(file_path):
            os.remove(file_path)

        delete_screenshot(image_id)

        flash("Screenshot deleted successfully.")

    else:
        flash("Screenshot not found.")

    return redirect(url_for("home"))


# ==========================
# File Size Error
# ==========================

@app.errorhandler(413)
def file_too_large(error):

    flash("File is too large. Maximum upload size is 10 MB.")

    return redirect(url_for("home"))


# ==========================
# Run Application
# ==========================

if __name__ == "__main__":

    initialize_database()

    app.run(
        host="127.0.0.1",
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
