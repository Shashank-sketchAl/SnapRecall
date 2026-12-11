
import sqlite3
import json

from pathlib import Path
from contextlib import contextmanager


# ==========================
# Database Configuration
# ==========================

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_FOLDER = BASE_DIR / "database"

DATABASE_PATH = DATABASE_FOLDER / "snaprecall.db"


# ==========================
# Database Connection
# ==========================

@contextmanager
def get_connection():

    DATABASE_FOLDER.mkdir(parents=True, exist_ok=True)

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


# ==========================
# Initialize Database
# ==========================

def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS screenshots (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                filename TEXT NOT NULL,

                original_name TEXT NOT NULL,

                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                extracted_text TEXT,

                ocr_status TEXT DEFAULT 'completed',

                embedding TEXT,

                category TEXT DEFAULT 'General'

            )
        """)

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(screenshots)"
            ).fetchall()
        }

        migrations = {

            "extracted_text":
                "ALTER TABLE screenshots ADD COLUMN extracted_text TEXT",

            "ocr_status":
                "ALTER TABLE screenshots ADD COLUMN ocr_status TEXT DEFAULT 'completed'",

            "embedding":
                "ALTER TABLE screenshots ADD COLUMN embedding TEXT",

            "category":
                "ALTER TABLE screenshots ADD COLUMN category TEXT DEFAULT 'General'",

        }

        for column, sql in migrations.items():

            if column not in columns:
                connection.execute(sql)


# ==========================
# Add Screenshot
# ==========================

def add_screenshot(
    filename,
    original_name,
    extracted_text="",
    ocr_status="completed",
    category="General"
):

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO screenshots (

                filename,
                original_name,
                extracted_text,
                ocr_status,
                category

            )

            VALUES (?, ?, ?, ?, ?)

        """, (
            filename,
            original_name,
            extracted_text,
            ocr_status,
            category
        ))


# ==========================
# Get All Screenshots
# ==========================

def get_all_screenshots():

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT *
            FROM screenshots
            ORDER BY uploaded_at DESC
        """).fetchall()

        return screenshots


# ==========================
# Get Screenshot By ID
# ==========================

def get_screenshot_by_id(image_id):

    with get_connection() as connection:

        screenshot = connection.execute("""
            SELECT *
            FROM screenshots
            WHERE id = ?
        """, (image_id,)).fetchone()

        return screenshot


# ==========================
# Delete Screenshot
# ==========================

def delete_screenshot(image_id):

    with get_connection() as connection:

        connection.execute("""
            DELETE FROM screenshots
            WHERE id = ?
        """, (image_id,))


# ==========================
# Keyword Search
# ==========================

def search_screenshots(query):

    search_term = f"%{query}%"

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT *
            FROM screenshots

            WHERE extracted_text LIKE ?
               OR original_name LIKE ?

            ORDER BY uploaded_at DESC

        """, (search_term, search_term)).fetchall()

        return screenshots


# ==========================
# Save Embedding
# ==========================

def save_embedding(filename, embedding):

    embedding_json = json.dumps(embedding)

    with get_connection() as connection:

        connection.execute("""
            UPDATE screenshots
            SET embedding = ?
            WHERE filename = ?

        """, (embedding_json, filename))


# ==========================
# Get Screenshots With Embeddings
# ==========================

def get_screenshots_with_embeddings():

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT *
            FROM screenshots

            WHERE embedding IS NOT NULL

            ORDER BY uploaded_at DESC

        """).fetchall()

        return screenshots


# ==========================
# Save Category
# Used by categorize_existing.py
# ==========================

def save_category(filename, category):

    with get_connection() as connection:

        connection.execute("""
            UPDATE screenshots
            SET category = ?
            WHERE filename = ?

        """, (category, filename))


# ==========================
# Get Screenshots By Category
# ==========================

def get_screenshots_by_category(category):

    with get_connection() as connection:

        screenshots = connection.execute("""
            SELECT *
            FROM screenshots

            WHERE category = ?

            ORDER BY uploaded_at DESC

        """, (category,)).fetchall()

        return screenshots


# ==========================
# Manually Update Category
# ==========================

def update_screenshot_category(image_id, category):

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE screenshots

            SET category = ?

            WHERE id = ?

        """, (category, image_id))

        return cursor.rowcount > 0
