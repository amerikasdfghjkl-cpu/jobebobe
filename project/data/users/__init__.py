from typing import Literal
from datetime import datetime
from zoneinfo import ZoneInfo
from data import get_db

WarningType = Literal["add", "take"]


async def add_user(user_id: int, referrer_id: int | None = None) -> None:
    async with get_db() as db:
        await db.execute(
            "INSERT INTO users (user_id, referrer_id) VALUES (?, ?)",
            (user_id, referrer_id),
        )

        if referrer_id:
            await db.execute(
                "UPDATE users SET referrals_count = referrals_count + 1 WHERE user_id = ?",
                (referrer_id,),
            )

        await db.commit()


async def get_user(user_id: int) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute(
            """
            SELECT balance, total_balance, total_phones_added, level, warns, referrer_id, 
                   referrals_count, referral_earned, rented_today
            FROM users WHERE user_id = ?
            """,
            (user_id,),
        )
        row = await cursor.fetchone()

    if row:
        return {
            "balance": row[0],
            "total_balance": row[1],
            "total_phones_added": row[2],
            "level": row[3],
            "warns": row[4],
            "referrer_id": row[5],
            "referrals_count": row[6],
            "referral_earned": row[7],
            "rented_today": row[8],
        }
    return None


async def get_users() -> list[int]:
    async with get_db() as db:
        cursor = await db.execute("SELECT user_id FROM users")
        rows = await cursor.fetchall()
    return [row[0] for row in rows]


async def add_balance(user_id: int, amount: float) -> None:
    async with get_db() as db:
        await db.execute(
            """
            UPDATE users
            SET total_balance = total_balance + ?,
                balance = balance + ?
            WHERE user_id = ?
            """,
            (amount, amount, user_id),
        )
        await db.commit()


async def take_balance(user_id: int, amount: float) -> bool:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT balance FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()

        if row and row[0] >= amount:
            await db.execute(
                "UPDATE users SET balance = balance - ? WHERE user_id = ?",
                (amount, user_id),
            )
            await db.commit()
            return True

    return False


async def warn_user(user_id: int, amount: int, warn_type: WarningType) -> bool:
    if amount < 0:
        return False

    async with get_db() as db:
        if warn_type == "add":
            await db.execute(
                "UPDATE users SET warns = warns + ? WHERE user_id = ?",
                (amount, user_id),
            )
            await db.commit()
            return True

        elif warn_type == "take":
            cursor = await db.execute(
                "SELECT warns FROM users WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()

            if row and row[0] >= amount:
                await db.execute(
                    "UPDATE users SET warns = warns - ? WHERE user_id = ?",
                    (amount, user_id),
                )
                await db.commit()
                return True

    return False


async def get_user_history(user_id: int) -> list[dict]:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id, phone, timedate FROM user_history_phones WHERE user_id = ?",
            (user_id,),
        )
        rows = await cursor.fetchall()

    return [{"id": row[0], "phone": row[1], "timedate": row[2]} for row in rows]


async def add_user_history(user_id: int, phone: str) -> None:
    time = datetime.now(ZoneInfo("Europe/Moscow")).isoformat()
    async with get_db() as db:
        await db.execute(
            "INSERT INTO user_history_phones (user_id, phone, timedate) VALUES (?, ?, ?)",
            (user_id, phone, time),
        )
        await db.commit()


async def update_level(user_id: int, level: int) -> None:
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET level = ? WHERE user_id = ?",
            (level, user_id),
        )
        await db.commit()


async def add_referral_earned(referrer_id: int, amount: float) -> None:
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET referral_earned = referral_earned +? WHERE user_id =?",
            (amount, referrer_id),
        )
        await db.commit()
