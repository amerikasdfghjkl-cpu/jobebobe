from typing import Dict, List
from data import get_db


async def get_all_chats() -> List[Dict[str, str]]:
    async with get_db() as db:
        cursor = await db.execute("SELECT id, url FROM linked_chats")
        rows = await cursor.fetchall()
        await cursor.close()
        return [{"id": row[0], "url": row[1]} for row in rows]


async def get_chat(url: str) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM linked_chats WHERE url = ?", (url,))
        row = await cursor.fetchone()
        await cursor.close()
        if row:
            return {"id": row[0], "url": row[1]}
        return None


async def add_chat(url: str) -> None:
    async with get_db() as db:
        await db.execute("INSERT INTO linked_chats (url) VALUES (?)", (url,))
        await db.commit()


async def remove_chat_by_id(chat_id: int) -> None:
    async with get_db() as db:
        await db.execute("DELETE FROM linked_chats WHERE id = ?", (chat_id,))
        await db.commit()


async def remove_all_chats() -> None:
    async with get_db() as db:
        await db.execute("DELETE FROM linked_chats")
        await db.commit()


async def get_all_chats_vers() -> List[Dict[str, str]]:
    async with get_db() as db:
        cursor = await db.execute("SELECT id, url FROM linked_chats_vers")
        rows = await cursor.fetchall()
        await cursor.close()
        return [{"id": row[0], "url": row[1]} for row in rows]


async def get_chat_vers(url: str) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM linked_chats_vers WHERE url = ?", (url,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        if row:
            return {"id": row[0], "url": row[1]}
        return None


async def add_chat_vers(url: str) -> None:
    async with get_db() as db:
        await db.execute("INSERT INTO linked_chats_vers (url) VALUES (?)", (url,))
        await db.commit()


async def remove_chat_by_id_vers(chat_id: int) -> None:
    async with get_db() as db:
        await db.execute("DELETE FROM linked_chats_vers WHERE id = ?", (chat_id,))
        await db.commit()


async def remove_all_chats_vers() -> None:
    async with get_db() as db:
        await db.execute("DELETE FROM linked_chats_vers")
        await db.commit()
