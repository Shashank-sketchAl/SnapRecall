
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
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def add_screenshot(filename, original_name):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO screenshots (filename, original_name)
            VALUES (?, ?)
            """,
            (filename, original_name)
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
