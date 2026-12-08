
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "database" / "snaprecall.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection



def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS screenshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL UNIQUE,
                original_name TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                extracted_text TEXT DEFAULT '',
                ocr_status TEXT DEFAULT 'pending'
            )
        """)

        # Add these columns to an older database too.
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(screenshots)"
            ).fetchall()
        }

        if "extracted_text" not in columns:
            connection.execute(
                "ALTER TABLE screenshots "
                "ADD COLUMN extracted_text TEXT DEFAULT ''"
            )

        if "ocr_status" not in columns:
            connection.execute(
                "ALTER TABLE screenshots "
                "ADD COLUMN ocr_status TEXT DEFAULT 'pending'"
            )




def add_screenshot(
    filename,
    original_name,
    extracted_text="",
    ocr_status="completed"
):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO screenshots (
                filename,
                original_name,
                extracted_text,
                ocr_status
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                filename,
                original_name,
                extracted_text,
                ocr_status
            )
        )



def get_all_screenshots():
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM screenshots
            ORDER BY uploaded_at DESC
            """
        ).fetchall()


def get_screenshot_by_id(image_id):
    with get_connection() as connection:
        return connection.execute(
            "SELECT * FROM screenshots WHERE id = ?",
            (image_id,)
        ).fetchone()


def delete_screenshot(image_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM screenshots WHERE id = ?",
            (image_id,)
        )
def search_screenshots(query):
    search_term = f"%{query}%"

    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM screenshots
            WHERE extracted_text LIKE ?
               OR original_name LIKE ?
            ORDER BY uploaded_at DESC
            """,
            (search_term, search_term)
        ).fetchall()
