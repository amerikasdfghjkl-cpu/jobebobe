from typing import Literal
from data import get_db

AdminType = Literal["add", "take"]


async def admin_control(user_id: int, admin_type: AdminType):
    async with get_db() as db:
        if admin_type == "add":
            await db.execute(
                "INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (user_id,)
            )
        elif admin_type == "take":
            await db.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
        await db.commit()


async def get_admins() -> list[int]:
    async with get_db() as db:
        async with db.execute("SELECT user_id FROM admins") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]


async def is_admin(user_id: int) -> bool:
    admins = await get_admins()
    return user_id in admins


async def get_bot_state() -> bool:
    async with get_db() as db:
        async with db.execute(
            "SELECT bot_running FROM admin_panel WHERE id = 1"
        ) as cursor:
            row = await cursor.fetchone()
            return bool(row[0]) if row else False


async def set_bot_state(running: bool) -> None:
    async with get_db() as db:
        await db.execute(
            "UPDATE admin_panel SET bot_running = ? WHERE id = 1", (int(running),)
        )
        await db.commit()
