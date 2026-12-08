
from pathlib import Path
from uuid import uuid4

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
)

from werkzeug.utils import secure_filename

from ml.ocr_engine import extract_text

from database.db import (
    initialize_database,
    add_screenshot,
    get_all_screenshots,
    get_screenshot_by_id,
    delete_screenshot,
    search_screenshots,
)


# --------------------------------------------------
# Flask application configuration
# --------------------------------------------------

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_FOLDER = BASE_DIR / "uploads" / "screenshots"

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
app.secret_key = "change-this-development-key"

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Helper function
# --------------------------------------------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# --------------------------------------------------
# Homepage and search
# --------------------------------------------------

@app.route("/")
def home():
    query = request.args.get("q", "").strip()

    if query:
        screenshots = search_screenshots(query)
    else:
        screenshots = get_all_screenshots()

    return render_template(
        "index.html",
        screenshots=screenshots,
        query=query,
    )


# --------------------------------------------------
# Upload screenshot and extract text
# --------------------------------------------------

@app.route("/upload", methods=["POST"])
def upload_screenshot():
    file = request.files.get("screenshot")

    if not file or file.filename == "":
        flash("Please select an image first.")
        return redirect(url_for("home"))

    original_name = secure_filename(file.filename)

    if not original_name:
        flash("Invalid filename.")
        return redirect(url_for("home"))

    if not allowed_file(original_name):
        flash("Please upload PNG, JPG, JPEG, or WEBP images.")
        return redirect(url_for("home"))

    extension = original_name.rsplit(".", 1)[1].lower()

    unique_filename = f"{uuid4().hex}.{extension}"

    save_path = UPLOAD_FOLDER / unique_filename

    # Save screenshot locally.
    file.save(save_path)

    # Extract text using OCR.
    try:
        extracted_text = extract_text(save_path)
        ocr_status = "completed"

    except Exception as error:
        print(f"OCR failed: {error}")

        extracted_text = ""
        ocr_status = "failed"

    # Store screenshot details in SQLite.
    try:
        add_screenshot(
            unique_filename,
            original_name,
            extracted_text,
            ocr_status,
        )

    except Exception:
        save_path.unlink(missing_ok=True)
        raise

    if ocr_status == "completed":
        flash("Screenshot uploaded and text extracted!")
    else:
        flash("Screenshot uploaded, but OCR could not read it.")

    return redirect(url_for("home"))


# --------------------------------------------------
# Display uploaded images
# --------------------------------------------------

@app.route("/images/<filename>")
def uploaded_image(filename):
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
    )


# --------------------------------------------------
# Delete screenshot
# --------------------------------------------------

@app.route("/delete/<int:image_id>", methods=["POST"])
def delete_image(image_id):
    screenshot = get_screenshot_by_id(image_id)

    if screenshot is None:
        flash("Screenshot not found.")
        return redirect(url_for("home"))

    image_path = UPLOAD_FOLDER / screenshot["filename"]

    # Delete database record.
    delete_screenshot(image_id)

    # Delete image file.
    if image_path.is_file():
        image_path.unlink()

    flash("Screenshot deleted.")

    return redirect(url_for("home"))


# --------------------------------------------------
# Handle file size error
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):
    flash("Image is too large. Maximum size is 10 MB.")
    return redirect(url_for("home"))


# --------------------------------------------------
# Start application
# --------------------------------------------------

if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
