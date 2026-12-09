
import sqlite3
import json
from pathlib import Path
from contextlib import contextmanager


# --------------------------------------------------
# Database configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_FOLDER = BASE_DIR / "database"
DATABASE_PATH = DATABASE_FOLDER / "snaprecall.db"

DATABASE_FOLDER.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Database connection
# --------------------------------------------------

@contextmanager
def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# Initialize database
# --------------------------------------------------

def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS screenshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                original_name TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                extracted_text TEXT DEFAULT '',
                ocr_status TEXT DEFAULT 'completed',
                embedding TEXT
            )
        """)

        # Support older databases
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(screenshots)"
            ).fetchall()
        }

        if "extracted_text" not in columns:
            connection.execute("""
                ALTER TABLE screenshots
                ADD COLUMN extracted_text TEXT DEFAULT ''
            """)

        if "ocr_status" not in columns:
            connection.execute("""
                ALTER TABLE screenshots
                ADD COLUMN ocr_status TEXT DEFAULT 'completed'
            """)

        if "embedding" not in columns:
            connection.execute("""
                ALTER TABLE screenshots
                ADD COLUMN embedding TEXT
            """)


# --------------------------------------------------
# Add screenshot
# --------------------------------------------------

def add_screenshot(
    filename,
    original_name,
    extracted_text="",
    ocr_status="completed",
):

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO screenshots (
                filename,
                original_name,
                extracted_text,
                ocr_status
            )
            VALUES (?, ?, ?, ?)
        """, (
            filename,
            original_name,
            extracted_text,
            ocr_status,
        ))


# --------------------------------------------------
# Get all screenshots
# --------------------------------------------------

def get_all_screenshots():

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT *
            FROM screenshots
            ORDER BY uploaded_at DESC
        """).fetchall()

        return screenshots


# --------------------------------------------------
# Get screenshot by ID
# --------------------------------------------------

def get_screenshot_by_id(image_id):

    with get_connection() as connection:

        screenshot = connection.execute("""
            SELECT *
            FROM screenshots
            WHERE id = ?
        """, (image_id,)).fetchone()

        return screenshot


# --------------------------------------------------
# Delete screenshot record
# --------------------------------------------------

def delete_screenshot(image_id):

    with get_connection() as connection:

        connection.execute("""
            DELETE FROM screenshots
            WHERE id = ?
        """, (image_id,))


# --------------------------------------------------
# Keyword search
# --------------------------------------------------

def search_screenshots(query):

    search_term = f"%{query}%"

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT *
            FROM screenshots
            WHERE extracted_text LIKE ?
               OR original_name LIKE ?
            ORDER BY uploaded_at DESC
        """, (
            search_term,
            search_term,
        )).fetchall()

        return screenshots


# --------------------------------------------------
# Save embedding
# --------------------------------------------------

def save_embedding(filename, embedding):

    embedding_json = json.dumps(embedding)

    with get_connection() as connection:

        connection.execute("""
            UPDATE screenshots
            SET embedding = ?
            WHERE filename = ?
        """, (
            embedding_json,
            filename,
        ))


# --------------------------------------------------
# Get screenshots that have embeddings
# --------------------------------------------------

def get_screenshots_with_embeddings():

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT
                id,
                filename,
                original_name,
                extracted_text,
                uploaded_at,
                embedding
            FROM screenshots
            WHERE embedding IS NOT NULL
        """).fetchall()

        return screenshots
