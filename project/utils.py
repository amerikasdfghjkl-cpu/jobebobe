import re
from aiogram.types import Message, BotCommand, BotCommandScopeDefault
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

async def get_chat_id_from_url(bot: Bot, data: dict) -> int | None:
    url = data.get("url")
    try:
        if url.startswith("t.me/"):
            url = url.removeprefix("t.me/").removeprefix("https://").removeprefix("http://")
        
        if "/" not in url and not url.startswith("c/"):
            chat = await bot.get_chat(url)
            return chat.id

        if url.startswith("c/"):
            parts = url.split("/")
            if len(parts) == 3:
                chat_id = int(f"-100{parts[1]}")
                return chat_id
            elif len(parts) == 2: 
                chat_id = int(f"-100{parts[1]}")
                return chat_id

    except TelegramBadRequest:
        return None


def formating_message_to_url(message: Message) -> str:
    if message.chat.username:
        return f"t.me/{message.chat.username}"
    elif message.message_thread_id and message.chat.id:
        chat_part = str(message.chat.id)[4:]
        return f"t.me/c/{chat_part}/{message.message_thread_id}"
    elif message.chat.id:
        chat_part = str(message.chat.id)[4:]
        return f"t.me/c/{chat_part}"


def increment_last_digit_in_url(url: str) -> str:
    return re.sub(r"(\d+)(?!.*\d)", lambda m: str(int(m.group(1)) + 1), url)


def extract_russian_number(text: str) -> str | None:
    digits = re.sub(r"\D", "", text)
    if digits.startswith("8") and len(digits) == 11:
        return "7" + digits[1:]
    elif digits.startswith("7") and len(digits) == 11:
        return digits
    elif digits.startswith("9") and len(digits) == 10:
        return "7" + digits
    elif digits.startswith("007") and len(digits) == 13:
        return digits[2:]
    elif text.startswith("+7") and len(digits) == 11:
        return digits
    return None


def mask_phone(raw_phone: str, is_owner: bool) -> str:
    phone = extract_russian_number(raw_phone)
    if not phone:
        return raw_phone

    if is_owner:
        return f"+{phone[0]}-{phone[1:4]}-{phone[4:7]}-{phone[7:]}"
    else:
        return f"+{phone[0]}-{phone[1:4]}-XXX-{phone[7:]}"


def format_phone_number(raw_phone: str) -> str:
    phone = extract_russian_number(raw_phone)
    if not phone:
        return phone

    formatted_phone = "+{}-{}-{}-{}".format(phone[0], phone[1:4], phone[4:7], phone[7:])

    return formatted_phone


async def set_default_commands(bot: Bot):
    commands = [
        BotCommand(command="/menu", description="🏠 Главное меню"),
        BotCommand(command="/help", description="🆘 Помощь"),
        BotCommand(command="/queue", description="📋 Очередь"),
    ]

    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())
