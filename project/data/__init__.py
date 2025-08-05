import aiosqlite
from contextlib import asynccontextmanager

DB_PATH = "data/sqlite.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_panel (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                bot_running BOOLEAN DEFAULT 0
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY
            )
            """
        )

        await db.execute(
            """
            INSERT OR IGNORE INTO admin_panel (id, bot_running)
            VALUES (1, 0)
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance REAL DEFAULT 0.0,
                total_balance REAL DEFAULT 0.0,
                total_phones_added INTEGER DEFAULT 0,
                level INTEGER DEFAULT 1,
                warns REAL DEFAULT 0.0,
                rented_today INTEGER DEFAULT 0,
                referrer_id INTEGER,
                referrals_count INTEGER DEFAULT 0,
                referral_earned REAL DEFAULT 0.0
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS user_history_phones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                phone TEXT NOT NULL,
                timedate TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                phone TEXT NOT NULL,
                type TEXT NOT NULL,
                add_time TEXT NOT NULL,
                start_time TEXT DEFAULT NULL,
                rate REAL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                chat_id INTEGER PRIMARY KEY,
                message_id INTEGER NOT NULL
                )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS linked_chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL
            );
            """
        )
        
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS linked_chats_vers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL
            );
            """
        )

        await db.commit()


@asynccontextmanager
async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    try:
        yield db
    finally:
        await db.close()