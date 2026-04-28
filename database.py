import sqlite3
from datetime import date, datetime
from config import DB_PATH

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id   INTEGER PRIMARY KEY,
            username  TEXT,
            full_name TEXT,
            joined_at TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            code      TEXT UNIQUE NOT NULL,
            file_id   TEXT NOT NULL,
            file_type TEXT NOT NULL DEFAULT 'video',
            caption   TEXT,
            added_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS downloads (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            movie_code TEXT NOT NULL,
            downloaded_at TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()
    conn.close()

# ─── Users ────────────────────────────────────────────────────────────────────
def add_user(user_id: int, username: str, full_name: str):
    conn = get_conn()
    conn.execute("""
        INSERT OR IGNORE INTO users (user_id, username, full_name)
        VALUES (?, ?, ?)
    """, (user_id, username, full_name))
    conn.commit()
    conn.close()

def get_users_count() -> int:
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    return count

def get_all_users() -> list[int]:
    conn = get_conn()
    rows = conn.execute("SELECT user_id FROM users").fetchall()
    conn.close()
    return [r[0] for r in rows]

# ─── Movies ───────────────────────────────────────────────────────────────────
def add_movie(code: str, file_id: str, file_type: str, caption: str):
    conn = get_conn()
    conn.execute("""
        INSERT INTO movies (code, file_id, file_type, caption)
        VALUES (?, ?, ?, ?)
    """, (code, file_id, file_type, caption))
    conn.commit()
    conn.close()

def update_movie(code: str, file_id: str, file_type: str, caption: str):
    conn = get_conn()
    conn.execute("""
        UPDATE movies SET file_id=?, file_type=?, caption=?, added_at=datetime('now')
        WHERE code=?
    """, (file_id, file_type, caption, code))
    conn.commit()
    conn.close()

def get_movie_by_code(code: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT id, code, file_id, file_type, caption FROM movies WHERE code=?",
        (code,)
    ).fetchone()
    conn.close()
    if row:
        return tuple(row)
    return None

def get_movies_count() -> int:
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
    conn.close()
    return count

def get_all_movies(limit: int = 50, offset: int = 0) -> list[tuple]:
    """(id, code, file_type, added_at) ro'yxati qaytaradi"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, code, file_type, added_at FROM movies ORDER BY CAST(code AS INTEGER) ASC LIMIT ? OFFSET ?",
        (limit, offset)
    ).fetchall()
    conn.close()
    return [tuple(r) for r in rows]

def delete_movie(code: str) -> bool:
    conn = get_conn()
    cur = conn.execute("DELETE FROM movies WHERE code=?", (code,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted

# ─── Downloads ────────────────────────────────────────────────────────────────
def log_download(user_id: int, movie_code: str):
    conn = get_conn()
    conn.execute("""
        INSERT INTO downloads (user_id, movie_code) VALUES (?, ?)
    """, (user_id, movie_code))
    conn.commit()
    conn.close()

def get_movie_download_count(code: str) -> int:
    conn = get_conn()
    count = conn.execute(
        "SELECT COUNT(*) FROM downloads WHERE movie_code=?", (code,)
    ).fetchone()[0]
    conn.close()
    return count

def get_total_downloads() -> int:
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM downloads").fetchone()[0]
    conn.close()
    return count

def get_daily_active() -> int:
    conn = get_conn()
    today = date.today().isoformat()
    count = conn.execute("""
        SELECT COUNT(DISTINCT user_id) FROM downloads
        WHERE DATE(downloaded_at) = ?
    """, (today,)).fetchone()[0]
    conn.close()
    return count

def get_top_movies(limit: int = 5) -> list[tuple]:
    conn = get_conn()
    rows = conn.execute("""
        SELECT movie_code, COUNT(*) as cnt
        FROM downloads
        GROUP BY movie_code
        ORDER BY cnt DESC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [(r[0], r[1]) for r in rows]
