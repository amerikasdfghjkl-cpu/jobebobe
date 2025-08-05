from data import get_db


async def add_message(chat_id: int, message_id: str):
    async with get_db() as db:
        await db.execute(
            "INSERT OR IGNORE INTO messages (chat_id, message_id) VALUES (?,?)",
            (chat_id, message_id),
        )
        await db.commit()


async def get_message(chat_id: int) -> dict | None:
    async with get_db() as db:
        async with db.execute(
            "SELECT message_id FROM messages WHERE chat_id =?",
            (chat_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return {
                    "message_id": row[0],
                    "chat_id": chat_id,
                }
            return None


async def delete_message(chat_id: int):
    async with get_db() as db:
        await db.execute("DELETE FROM messages WHERE chat_id =?", (chat_id,))
        await db.commit()
