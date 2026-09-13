import sqlite3

DB_NAME = "messages.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        group_message_id INTEGER NOT NULL UNIQUE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        last_name TEXT,
        is_banned INTEGER DEFAULT 0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Upgrade databases created by older versions.
    existing = {row[1] for row in cur.execute("PRAGMA table_info(users)").fetchall()}
    for column, definition in (
        ("username", "TEXT"),
        ("first_name", "TEXT"),
        ("last_name", "TEXT"),
        ("updated_at", "TIMESTAMP"),
    ):
        if column not in existing:
            cur.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS group_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL UNIQUE,
        user_id INTEGER,
        username TEXT,
        first_name TEXT,
        message_type TEXT,
        text TEXT,
        file_id TEXT,
        caption TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()


def register_user(user_id, username=None, first_name=None, last_name=None):
    """Save/update the identity of a user who interacted with the bot."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO users (user_id, username, first_name, last_name, is_banned, updated_at)
        VALUES (?, ?, ?, ?, 0, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            username=excluded.username,
            first_name=excluded.first_name,
            last_name=excluded.last_name,
            updated_at=CURRENT_TIMESTAMP
    """, (user_id, username, first_name, last_name))
    conn.commit()
    conn.close()


def save_message(user_id, group_message_id, username=None, first_name=None, last_name=None):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT OR IGNORE INTO messages (user_id, group_message_id)
        VALUES (?, ?)
    """, (user_id, group_message_id))

    cur.execute("""
        INSERT INTO users (user_id, username, first_name, last_name, is_banned, updated_at)
        VALUES (?, ?, ?, ?, 0, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            username=COALESCE(excluded.username, users.username),
            first_name=COALESCE(excluded.first_name, users.first_name),
            last_name=COALESCE(excluded.last_name, users.last_name),
            updated_at=CURRENT_TIMESTAMP
    """, (user_id, username, first_name, last_name))

    conn.commit()
    conn.close()


def get_user(group_message_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM messages WHERE group_message_id=?", (group_message_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_user_info(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT user_id, username, first_name, last_name, is_banned, updated_at
        FROM users WHERE user_id=?
    """, (user_id,))
    row = cur.fetchone()
    conn.close()
    return row


def save_group_message(chat_id, message_id, user_id=None, username=None, first_name=None,
                       message_type=None, text=None, file_id=None, caption=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT OR IGNORE INTO group_messages
        (chat_id, message_id, user_id, username, first_name, message_type, text, file_id, caption)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (chat_id, message_id, user_id, username, first_name, message_type, text, file_id, caption))
    conn.commit()
    conn.close()


def get_group_message(message_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT chat_id, message_id, user_id, username, first_name,
               message_type, text, file_id, caption, created_at
        FROM group_messages WHERE message_id=?
    """, (message_id,))
    row = cur.fetchone()
    conn.close()
    return row


def get_recent_group_messages(limit=20):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT chat_id, message_id, user_id, username, first_name,
               message_type, text, file_id, caption, created_at
        FROM group_messages ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    conn.close()
    return rows


def ban_user(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO users (user_id, is_banned) VALUES (?, 1)
        ON CONFLICT(user_id) DO UPDATE SET is_banned=1
    """, (user_id,))
    conn.commit()
    conn.close()


def unban_user(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()


def is_banned(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT is_banned FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return bool(row and row[0] == 1)


def get_all_users():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT user_id, username, first_name, last_name, is_banned FROM users ORDER BY updated_at DESC")
    users = cur.fetchall()
    conn.close()
    return users
