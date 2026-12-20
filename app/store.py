"""Saves chats and ratings in one SQLite file."""
import json
import sqlite3
from contextlib import closing

from config import ROOT

DB = ROOT / "chats.db"

TABLES = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    chat_id TEXT NOT NULL,
    role TEXT NOT NULL,              -- naqid, mubdi or muwatin
    speaker TEXT NOT NULL,           -- user or assistant
    text TEXT NOT NULL,
    model TEXT,
    wrong_quotes TEXT,               -- JSON list
    long_text INTEGER,               -- 1 when a paragraph is over the limit
    first_seconds REAL,              -- wait before the answer started
    created TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS by_chat ON messages (chat_id, role, id);
CREATE TABLE IF NOT EXISTS ratings (
    message_id INTEGER PRIMARY KEY REFERENCES messages (id),
    good INTEGER NOT NULL
);
"""


def _open():
    db = sqlite3.connect(DB)
    db.executescript(TABLES)
    return db


def history(chat_id, role, limit):
    with closing(_open()) as db:
        rows = db.execute(
            "SELECT speaker, text FROM messages WHERE chat_id = ? AND role = ? "
            "ORDER BY id DESC LIMIT ?", (chat_id, role, limit)).fetchall()
    return [{"role": speaker, "content": text} for speaker, text in reversed(rows)]


def save_exchange(chat_id, role, question, answer, model, wrong, long_text, first_seconds):
    """Saves the question and its answer together, and returns the answer's id."""
    with closing(_open()) as db, db:
        db.execute("INSERT INTO messages (chat_id, role, speaker, text) VALUES (?, ?, 'user', ?)",
                   (chat_id, role, question))
        return db.execute(
            "INSERT INTO messages (chat_id, role, speaker, text, model, wrong_quotes, long_text, "
            "first_seconds) VALUES (?, ?, 'assistant', ?, ?, ?, ?, ?)",
            (chat_id, role, answer, model, json.dumps(wrong, ensure_ascii=False),
             long_text, first_seconds)).lastrowid


def rate(message_id, good):
    """Returns False when there is no such answer."""
    with closing(_open()) as db, db:
        if not db.execute("SELECT 1 FROM messages WHERE id = ? AND speaker = 'assistant'",
                          (message_id,)).fetchone():
            return False
        db.execute("INSERT OR REPLACE INTO ratings VALUES (?, ?)", (message_id, good))
        return True


def rating(message_id):
    with closing(_open()) as db:
        row = db.execute("SELECT good FROM ratings WHERE message_id = ?", (message_id,)).fetchone()
    return None if row is None else bool(row[0])
