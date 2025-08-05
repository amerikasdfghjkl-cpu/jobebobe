from typing import Literal
from datetime import datetime
from zoneinfo import ZoneInfo
from data import get_db

QueueType = Literal["pending", "working", "finished"]


async def get_queue(time: datetime, type: QueueType) -> list[dict]:
    date_str = time.date().isoformat()

    async with get_db() as db:
        cursor = await db.execute(
            """
            SELECT user_id, username, phone, type, add_time, start_time, rate
            FROM queue
            WHERE date(add_time) = ? AND type = ?
            ORDER BY add_time ASC
            """,
            (date_str, type),
        )
        rows = await cursor.fetchall()

    return [
        {
            "user_id": row[0],
            "username": row[1],
            "phone": row[2],
            "type": row[3],
            "add_time": row[4],
            "start_time": row[5],
            "rate": row[6],
        }
        for row in rows
    ]


async def add_to_queue(
    user_id: int, username: str, phone: str, add_time: str, type: QueueType, rate: float
):
    async with get_db() as db:
        await db.execute(
            """
            INSERT INTO queue (user_id, username, phone, type, add_time, rate)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, username, phone, type, add_time, rate),
        )
        await db.commit()


async def remove_from_queue(phone: str):
    async with get_db() as db:
        await db.execute("DELETE FROM queue WHERE phone = ?", (phone,))
        await db.commit()


async def update_start_time(phone: str, start_time: str, type: QueueType):
    async with get_db() as db:
        await db.execute(
            """
            UPDATE queue
            SET start_time = ?, type = ?
            WHERE phone = ?
            """,
            (start_time, type, phone),
        )
        await db.commit()


async def pop_from_queue(phone: str, type: QueueType) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM queue WHERE phone = ?", (phone,))
        row = await cursor.fetchone()

        if not row:
            return None

        await db.execute("UPDATE queue SET type = ? WHERE id = ?", (type, row[0]))
        await db.commit()

    return {
        "user_id": row[1],
        "username": row[2],
        "phone": row[3],
        "type": row[4],
        "add_time": row[5],
        "start_time": row[6],
        "rate": row[7],
    }


async def get_phone_info(phone: str) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM queue WHERE phone = ?", (phone,))
        row = await cursor.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "user_id": row[1],
        "username": row[2],
        "phone": row[3],
        "type": row[4],
        "add_time": row[5],
        "start_time": row[6],
        "rate": row[7],
    }


async def get_queue_today(type: QueueType) -> list[dict]:
    today = datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat()

    async with get_db() as db:
        cursor = await db.execute(
            "SELECT user_id, username, phone, type, add_time, start_time, rate FROM queue WHERE DATE(add_time) = ? AND type = ?",
            (
                today,
                type,
            ),
        )
        queue = await cursor.fetchall()

    return [
        {
            "user_id": row[0],
            "username": row[1],
            "phone": row[2],
            "type": row[3],
            "add_time": row[4],
            "start_time": row[5],
            "rate": row[6],
        }
        for row in queue
    ]


async def get_length_queue_today() -> int:
    today = datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat()
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM queue WHERE DATE(add_time) = ? AND type = ?",
            (
                today,
                "pending",
            ),
        )
        row = await cursor.fetchone()

    return row[0]


async def get_queue_length_today_for_user(user_id: int) -> int:
    today = datetime.now(ZoneInfo("Europe/Moscow")).date().isoformat()
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM queue WHERE user_id = ? AND DATE(add_time) = ? AND type = ?",
            (
                user_id,
                today,
                "pending",
            ),
        )
        row = await cursor.fetchone()

    return row[0]


async def set_type(phone: str, type: QueueType):
    async with get_db() as db:
        await db.execute("UPDATE queue SET type = ? WHERE phone = ?", (type, phone))
        await db.commit()


async def fetch_and_lock_pending_phone():
    async with get_db() as db:
        cursor = await db.execute(
            """
            SELECT id, user_id, username, phone, type, add_time, start_time, rate
            FROM queue
            WHERE type = 'pending'
            ORDER BY add_time ASC
            LIMIT 1
            """
        )
        row = await cursor.fetchone()

        if not row:
            return None

        queue_id = row[0]
        phone = row[3]

        cursor = await db.execute(
            """
            UPDATE queue
            SET type = 'working'
            WHERE id = ? AND type = 'pending'
            """,
            (queue_id,),
        )
        await db.commit()

        if cursor.rowcount == 0:
            return None

        return {
            "id": row[0],
            "user_id": row[1],
            "username": row[2],
            "phone": row[3],
            "type": row[4],
            "add_time": row[5],
            "start_time": row[6],
            "rate": row[7],
        }
