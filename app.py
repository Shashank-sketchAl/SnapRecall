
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

from database.db import (
    initialize_database,
    add_screenshot,
    get_all_screenshots,
    get_screenshot_by_id,
    delete_screenshot,
)

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads" / "screenshots"

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
app.secret_key = "change-this-development-key"

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


@app.route("/")
def home():
    screenshots = get_all_screenshots()
    return render_template("index.html", screenshots=screenshots)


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
    file.save(save_path)

    try:
        add_screenshot(unique_filename, original_name)
    except Exception:
        save_path.unlink(missing_ok=True)
        raise

    flash("Screenshot uploaded successfully!")
    return redirect(url_for("home"))


@app.route("/images/<filename>")
def uploaded_image(filename):
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


@app.route("/delete/<int:image_id>", methods=["POST"])
def delete_image(image_id):
    screenshot = get_screenshot_by_id(image_id)

    if screenshot is None:
        flash("Screenshot not found.")
        return redirect(url_for("home"))

    image_path = UPLOAD_FOLDER / screenshot["filename"]

    delete_screenshot(image_id)

    if image_path.is_file():
        image_path.unlink()

    flash("Screenshot deleted.")
    return redirect(url_for("home"))


@app.errorhandler(413)
def file_too_large(error):
    flash("Image is too large. Maximum size is 10 MB.")
    return redirect(url_for("home"))


if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
