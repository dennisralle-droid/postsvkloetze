"""
Verfolgt welche Posts bereits erstellt wurden.
Verhindert doppelte Posts pro Spiel/Mannschaft.
"""

import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "posts.db")


def init_db():
    """Erstellt die Datenbank wenn nicht vorhanden."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_name TEXT NOT NULL,
            match_key TEXT NOT NULL UNIQUE,
            post_type TEXT NOT NULL,
            home_team TEXT,
            away_team TEXT,
            result TEXT,
            match_date TEXT,
            post_text TEXT,
            image_path TEXT,
            created_at TEXT NOT NULL,
            posted_to_instagram INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def make_match_key(team_name, home_team, away_team, match_date, post_type):
    """Erstellt einen eindeutigen Schlüssel für ein Spiel."""
    return f"{team_name}|{home_team}|{away_team}|{match_date}|{post_type}"


def is_already_posted(team_name, home_team, away_team, match_date, post_type):
    """Prüft ob für dieses Spiel schon ein Post erstellt wurde."""
    init_db()
    key = make_match_key(team_name, home_team, away_team, match_date, post_type)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM posts WHERE match_key = ?", (key,))
    result = c.fetchone()
    conn.close()
    return result is not None


def save_post(team_name, home_team, away_team, result, match_date, 
              post_type, post_text, image_path=""):
    """Speichert einen erstellten Post in der Datenbank."""
    init_db()
    key = make_match_key(team_name, home_team, away_team, match_date, post_type)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("""
            INSERT OR REPLACE INTO posts 
            (team_name, match_key, post_type, home_team, away_team, result, 
             match_date, post_text, image_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (team_name, key, post_type, home_team, away_team, result,
              match_date, post_text, image_path, datetime.now().isoformat()))
        conn.commit()
        return True
    except Exception as e:
        print(f"Fehler beim Speichern: {e}")
        return False
    finally:
        conn.close()


def get_all_posts(limit=50):
    """Gibt alle gespeicherten Posts zurück."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT id, team_name, post_type, home_team, away_team, result, 
               match_date, post_text, image_path, created_at, posted_to_instagram
        FROM posts ORDER BY created_at DESC LIMIT ?
    """, (limit,))
    rows = c.fetchall()
    conn.close()
    
    columns = ["id", "team_name", "post_type", "home_team", "away_team", 
               "result", "match_date", "post_text", "image_path", "created_at", "posted_to_instagram"]
    return [dict(zip(columns, row)) for row in rows]


def mark_as_posted(post_id):
    """Markiert einen Post als auf Instagram veröffentlicht."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE posts SET posted_to_instagram = 1 WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()


def delete_post(post_id):
    """Löscht einen Post aus der Datenbank."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Datenbank initialisiert.")
    posts = get_all_posts()
    print(f"{len(posts)} Posts in der Datenbank.")
