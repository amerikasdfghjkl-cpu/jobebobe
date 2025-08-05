from typing import Literal
from enum import Enum
from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.exceptions import TelegramForbiddenError  # Добавлено
from data.users import get_user, add_user
from data.queue import (
    get_queue,
    get_length_queue_today,
    get_queue_length_today_for_user,
)
from utils import mask_phone
from data.admin import get_bot_state
from datetime import datetime
from zoneinfo import ZoneInfo
from config import LEVELS, SUBSCRIBTION_CHAT_ID, SUBSCRIBTION_CHAT_INVITE_LINK
from md2tgmd import escape
from logger import setup_logger  # Добавлено для логирования

logger = setup_logger("bot")  # Инициализация логгера

class ChatMemberStatus(Enum):
    CREATOR = "creator"
    ADMINISTRATOR = "administrator"
    MEMBER = "member"
    RESTRICTED = "restricted"
    LEFT = "left"
    KICKED = "kicked"

MemberStatus = Literal[
    ChatMemberStatus.CREATOR,
    ChatMemberStatus.ADMINISTRATOR,
    ChatMemberStatus.MEMBER,
    ChatMemberStatus.RESTRICTED,
    ChatMemberStatus.LEFT,
    ChatMemberStatus.KICKED,
]

router = Router()

async def check_subscription(
    bot: Bot,
    user_id: int,
) -> bool:
    try:
        member = await bot.get_chat_member(
            chat_id=SUBSCRIBTION_CHAT_ID, user_id=user_id
        )
        return member.status in [
            status.value
            for status in [
                ChatMemberStatus.CREATOR,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.MEMBER,
            ]
        ]
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота")
        return False
    except Exception as e:
        logger.error(f"Ошибка при проверке подписки для {user_id}: {e}")
        return False

WELCOME_TEXTS = {
    1: (
        "☎️ **Как сдать свой WhatsApp аккаунт?**\n"
        "> 1. Напишите **/menu** и нажмите на кнопку **«Сдать аккаунт»**. Бот попросит ввести вас номер телефона к которому **привязан WhatsApp**.\n"
        "> 2. Введите его и после **подтвердите правильность введенного номера**. Через несколько минут вам придет **сообщение с кодом который** вам нужно ввести в **приложении WhatsApp** [](https://itshef.com/kak-polzovatsya-whatsapp-na-kompyutere).\n"
        "> 3. После ввода кода **подтвердите** в боте, что **номер встал** (должна появиться сессия **Windows**, если ее нет, то нажмите на кнопку **«не встал»**).\n"
        "> \n"
        "> **❗️Заходить на аккаунт или отвязывать сессию можно только после Стопа. Если сделать это раньше, то вы не получите выплату!**\n"
        "\n"
        "📋 Страница — 1/3"
    ),
    2: (
        "**💰 Как проходит выплата?**\n"
        "> ⏰ В **конце рабочего дня** бот высылает вам **отчёт по вашим номерам** и **чек** в **t.me/send**.\n"
        "> 💱 **Доллары** (валюта **t.me/send**) можно **обменять на рубли** через нашего обменника – **t.me/WhatsRentManager**\n"
        "\n"
        "📋 Страница — 2/3"
    ),
    3: (
        "**🆙 Что такое уровни?**\n"
        "> 💰 Чем **выше ваш уровень**, тем **больше прайс**. Чтобы **повысить уровень** нужно активно **сдавать номера**:\n"
        + "".join(
            f"> ‌‌‌‌{lvl['level']}lvl – {15 if lvl['level'] == 2 else 100 if lvl['level'] == 3 else 0} ном. "
            f"({lvl['price_hour']}$/час)\n"
            for lvl in LEVELS
        )
        + "\n"
        + "📋 Страница — 3/3"
    ),
}

def welcome_markup(page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️",
                    callback_data=f"welcome_page:{page - 1 if page > 1 else 3}",
                ),
                InlineKeyboardButton(text="Начать", callback_data="welcome_start"),
                InlineKeyboardButton(
                    text="➡️",
                    callback_data=f"welcome_page:{page + 1 if page < 3 else 1}",
                ),
            ]
        ]
    )

def main_help(page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️",
                    callback_data=f"welcome_back:{page - 1 if page > 1 else 3}",
                ),
                InlineKeyboardButton(text="Назад", callback_data="welcome_start"),
                InlineKeyboardButton(
                    text="➡️",
                    callback_data=f"welcome_back:{page + 1 if page < 3 else 1}",
                ),
            ]
        ]
    )

main_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="⚙️ Профиль", callback_data="profile"),
            InlineKeyboardButton(text="🆘 Помощь", callback_data="help"),
        ],
        [
            InlineKeyboardButton(
                text="📲 Сдать Аккаунт", callback_data="submit_account"
            ),
            InlineKeyboardButton(
                text="📰 Новостник ", url="https://t.me/your_news_channel"
            ),
        ],
        [InlineKeyboardButton(text="🔄 Обновить информацию", callback_data="refresh")],
    ]
)

@router.message(CommandStart(deep_link=True))
async def start_command(message: Message, command: CommandObject):
    payload = command.args
    user_id = message.from_user.id
    sub = await check_subscription(message.bot, user_id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при попытке отправки сообщения о подписке")
            return
        return

    user = await get_user(user_id)

    if user is None:
        referrer_id = (
            int(payload[1:])
            if payload and payload.startswith("r") and payload[1:].isdigit()
            else None
        )
        await add_user(user_id, referrer_id=referrer_id)
        user = await get_user(user_id)

    if payload == "GetQueue":
        today = datetime.now(ZoneInfo("Europe/Moscow"))
        queue = await get_queue(today, "pending")

        if not queue:
            text = (
                "📋 *На данный момент очередь пуста*\n\n"
                f"`({today.strftime('%d.%m.%Y – %H:%M:%S')})`"
            )
        else:
            lines = [f"📋 *Сейчас в очереди – {len(queue)} номер*"]
            for i, row in enumerate(queue, 1):
                phone = row["phone"]
                start = datetime.fromisoformat(row["add_time"]).replace(
                    tzinfo=ZoneInfo("Europe/Moscow")
                )
                diff = today - start

                days = diff.days
                hours, remainder = divmod(diff.seconds, 3600)
                minutes, seconds = divmod(remainder, 60)

                duration_parts = []
                if days > 0:
                    duration_parts.append(f"{days}д.")
                if hours > 0:
                    duration_parts.append(f"{hours}ч.")
                if minutes > 0:
                    duration_parts.append(f"{minutes}м.")
                if seconds > 0:
                    duration_parts.append(f"{seconds}с.")

                duration = " ".join(duration_parts) if duration_parts else "только что"

                index_or_x = "✖️" if row["user_id"] == message.from_user.id else str(i)
                masked = mask_phone(
                    phone, is_owner=(row["user_id"] == message.from_user.id)
                )
                lines.append(f"{index_or_x}. `{masked}` — *{duration}*")

            lines.append(f"\n`({today.strftime('%d.%m.%Y – %H:%M:%S')})`")
            text = "\n".join(lines)

        markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🏠 Главное меню", callback_data="welcome_start"
                    ),
                    InlineKeyboardButton(
                        text="🔁 Обновить", callback_data="refresh_queue"
                    ),
                ]
            ]
        )

        try:
            await message.answer(text, reply_markup=markup, parse_mode="Markdown")
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при попытке показать очередь")
            return

@router.callback_query(F.data == "refresh_queue")
async def refresh_queue_callback(callback_query: CallbackQuery):
    now = datetime.now(ZoneInfo("Europe/Moscow"))
    queue = await get_queue(now, "pending")
    if not queue:
        text = (
            "📋 *На данный момент очередь пуста*\n\n"
            f"`({now.strftime('%d.%m.%Y – %H:%M:%S')})`"
        )
    else:
        lines = [f"📋 *Сейчас в очереди – {len(queue)} номер*"]
        for i, row in enumerate(queue, 1):
            phone = row["phone"]
            start = datetime.fromisoformat(row["add_time"]).replace(
                tzinfo=ZoneInfo("Europe/Moscow")
            )
            diff = now - start

            days = diff.days
            hours, remainder = divmod(diff.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)

            duration_parts = []
            if days > 0:
                duration_parts.append(f"{days}д.")
            if hours > 0:
                duration_parts.append(f"{hours}ч.")
            if minutes > 0:
                duration_parts.append(f"{minutes}м.")
            if seconds > 0:
                duration_parts.append(f"{seconds}с.")

            duration = " ".join(duration_parts) if duration_parts else "только что"

            index_or_x = (
                "✖️" if row["user_id"] == callback_query.from_user.id else str(i)
            )
            masked = mask_phone(
                phone, is_owner=(row["user_id"] == callback_query.from_user.id)
            )
            lines.append(f"{index_or_x}. `{masked}` — *{duration}*")

        lines.append(f"\n`({now.strftime('%d.%m.%Y – %H:%M:%S')})`")
        text = "\n".join(lines)

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏠 Главное меню", callback_data="welcome_start"
                ),
                InlineKeyboardButton(text="🔁 Обновить", callback_data="refresh_queue"),
            ]
        ]
    )

    try:
        await callback_query.message.edit_text(
            text, reply_markup=markup, parse_mode="Markdown"
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback_query.from_user.id} заблокировал бота при обновлении очереди")
        return
    await callback_query.answer()

@router.message(CommandStart(deep_link=False))
async def start_cmd(message: Message):
    user_id = message.from_user.id
    user = await get_user(user_id)

    sub = await check_subscription(message.bot, user_id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при попытке /start")
            return
        return

    if user is None:
        await add_user(user_id)
        user = await get_user(user_id)
        try:
            await message.answer(
                escape(WELCOME_TEXTS[1]),
                reply_markup=welcome_markup(1),
                parse_mode="MarkdownV2",
                disable_web_page_preview=True,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при показе приветственного сообщения")
            return
        return

    queue_total = await get_length_queue_today()
    user_queue = await get_queue_length_today_for_user(user_id)

    level_names = {1: "первый", 2: "второй", 3: "третий"}
    level_prices = {
        1: "12$/час",
        2: "14$/час",
        3: "16$/час",
    }
    level_name = level_names.get(user["level"], "неизвестный")
    level_price = level_prices.get(user["level"], "-")
    status = await get_bot_state()
    now = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y – %H:%M:%S")
    text = (
        "*🦄 WhatsRent | Office: Главное меню*\n\n"
        f"╔ Статус работы: *{'Работает' if status else 'Остановлен'}*\n"
        f"╠ Баланс: *{user['balance']:.1f}$* `(~{user['balance'] * 100:.1f}₽)`\n"
        f"╠ Уровень: *{level_name}* `({level_price})`\n"
        f"╚ Варны: *{user['warns']:.1f}/5* `(5 варнов = бан)`\n\n"
        f"╔ Общая очередь: *{queue_total}* [(посмотреть)](https://t.me/{(await message.bot.get_me()).username}?start=GetQueue)\n"
        f"╠ Ваши сегодняшние номера: *{user['rented_today']}*\n"
        f"╚ Ваши номера в очереди: *{user_queue}*\n\n"
        f"   `({now})`"
    )

    try:
        await message.answer(
            text,
            reply_markup=main_menu,
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при попытке показать главное меню")
        return

@router.message(Command("main"))
async def main_command(message: Message):
    user_id = message.from_user.id

    sub = await check_subscription(message.bot, user_id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при попытке /main")
            return
        return

    user = await get_user(user_id)
    queue_total = await get_length_queue_today()
    user_queue = await get_queue_length_today_for_user(user_id)
    level_names = {1: "первый", 2: "второй", 3: "третий"}
    level_prices = {
        1: "12$/час",
        2: "14$/час",
        3: "16$/час",
    }
    level_name = level_names.get(user["level"], "неизвестный")
    level_price = level_prices.get(user["level"], "-")
    status = await get_bot_state()

    now = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y – %H:%M:%S")

    text = (
        "*🦄 WhatsRent | Office: Главное меню*\n\n"
        f"╔ Статус работы: *{'Работает' if status else 'Остановлен'}*\n"
        f"╠ Баланс: *{user['balance']:.1f}$* `(~{user['balance'] * 100:.1f}₽)`\n"
        f"╠ Уровень: *{level_name}* `({level_price})`\n"
        f"╚ Варны: *{user['warns']:.1f}/5* `(5 варнов = бан)`\n\n"
        f"╔ Общая очередь: *{queue_total}* [(посмотреть)](https://t.me/{(await message.bot.get_me()).username}?start=GetQueue)\n"
        f"╠ Ваши сегодняшние номера: *{user['rented_today']}*\n"
        f"╚ Ваши номера в очереди: *{user_queue}*\n\n"
        f"   `({now})`"
    )

    try:
        await message.answer(
            text,
            reply_markup=main_menu,
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при попытке /main")
        return

@router.callback_query(F.data.startswith("welcome_page:"))
async def switch_welcome_page(callback: CallbackQuery):
    page = int(callback.data.split(":")[1])

    sub = await check_subscription(callback.bot, callback.from_user.id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await callback.message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {callback.from_user.id} заблокировал бота при попытке переключения страницы")
            return
        return

    if page in WELCOME_TEXTS:
        try:
            await callback.message.edit_text(
                escape(WELCOME_TEXTS[page]),
                reply_markup=welcome_markup(page),
                parse_mode="MarkdownV2",
                disable_web_page_preview=True,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {callback.from_user.id} заблокировал бота при переключении страницы")
            return
        await callback.answer()

@router.callback_query(F.data.startswith("welcome_back:"))
async def switch_welcome_page(callback: CallbackQuery):
    page = int(callback.data.split(":")[1])

    sub = await check_subscription(callback.bot, callback.from_user.id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await callback.message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {callback.from_user.id} заблокировал бота при возврате на страницу")
            return
        return

    if page in WELCOME_TEXTS:
        try:
            await callback.message.edit_text(
                escape(WELCOME_TEXTS[page]),
                reply_markup=main_help(page),
                parse_mode="MarkdownV2",
                disable_web_page_preview=True,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {callback.from_user.id} заблокировал бота при возврате на страницу")
            return
        await callback.answer()

@router.callback_query(F.data == "welcome_start")
async def start_button(callback: CallbackQuery):
    user_id = callback.from_user.id

    sub = await check_subscription(callback.bot, callback.from_user.id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await callback.message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при нажатии 'welcome_start'")
            return
        return

    user = await get_user(user_id)
    queue_total = await get_length_queue_today()
    user_queue = await get_queue_length_today_for_user(user_id)

    level_names = {1: "первый", 2: "второй", 3: "третий"}
    level_prices = {
        1: "12$/час",
        2: "14$/час",
        3: "16$/час",
    }
    level_name = level_names.get(user["level"], "неизвестный")
    level_price = level_prices.get(user["level"], "-")

    status = await get_bot_state()

    now = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y – %H:%M:%S")

    text = (
        "*🦄 WhatsRent | Office: Главное меню*\n\n"
        f"╔ Статус работы: *{'Работает' if status else 'Остановлен'}*\n"
        f"╠ Баланс: *{user['balance']:.1f}$* `(~{user['balance'] * 100:.1f}₽)`\n"
        f"╠ Уровень: *{level_name}* `({level_price})`\n"
        f"╚ Варны: *{user['warns']:.1f}/5* `(5 варнов = бан)`\n\n"
        f"╔ Общая очередь: *{queue_total}* [(посмотреть)](https://t.me/{(await callback.bot.get_me()).username}?start=GetQueue)\n"
        f"╠ Ваши сегодняшние номера: *{user['rented_today']}*\n"
        f"╚ Ваши номера в очереди: *{user_queue}*\n\n"
        f"   `({now})`"
    )

    try:
        await callback.message.edit_text(
            text,
            reply_markup=main_menu,
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при нажатии 'welcome_start'")
        return
    await callback.answer()

@router.callback_query(F.data == "refresh")
async def refresh_main_page(callback: CallbackQuery):
    user_id = callback.from_user.id

    sub = await check_subscription(callback.bot, callback.from_user.id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await callback.message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при обновлении страницы")
            return
        return

    user = await get_user(user_id)
    queue_total = await get_length_queue_today()
    user_queue = await get_queue_length_today_for_user(user_id)

    level_names = {1: "первый", 2: "второй", 3: "третий"}
    level_prices = {
        1: "12$/час",
        2: "14$/час",
        3: "16$/час",
    }
    level_name = level_names.get(user["level"], "неизвестный")
    level_price = level_prices.get(user["level"], "-")

    status = await get_bot_state()
    now = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y – %H:%M:%S")

    text = (
        "*🦄 WhatsRent | Office: Главное меню*\n\n"
        f"╔ Статус работы: *{'Работает' if status else 'Остановлен'}*\n"
        f"╠ Баланс: *{user['balance']:.1f}$* `(~{user['balance'] * 100:.1f}₽)`\n"
        f"╠ Уровень: *{level_name}* `({level_price})`\n"
        f"╚ Варны: *{user['warns']:.1f}/5* `(5 варнов = бан)`\n\n"
        f"╔ Общая очередь: *{queue_total}* [(посмотреть)](https://t.me/{(await callback.bot.get_me()).username}?start=GetQueue)\n"
        f"╠ Ваши сегодняшние номера: *{user['rented_today']}*\n"
        f"╚ Ваши номера в очереди: *{user_queue}*\n\n"
        f"   `({now})`"
    )

    try:
        await callback.message.edit_text(
            text,
            reply_markup=main_menu,
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при обновлении страницы")
        return
    await callback.answer("Информация обновлена ✅", show_alert=False)

@router.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery):
    sub = await check_subscription(callback.bot, callback.from_user.id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await callback.message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {callback.from_user.id} заблокировал бота при вызове помощи")
            return
        return
    try:
        await callback.message.edit_text(
            escape(WELCOME_TEXTS[1]),
            reply_markup=main_help(1),
            parse_mode="MarkdownV2",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback.from_user.id} заблокировал бота при вызове помощи")
        return

@router.message(Command("help"))
async def help_command(message: Message):
    user_id = message.from_user.id
    sub = await check_subscription(message.bot, user_id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при команде /help")
            return
        return
    try:
        await message.answer(
            escape(WELCOME_TEXTS[1]),
            reply_markup=main_help(1),
            parse_mode="MarkdownV2",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при команде /help")
        return

@router.message(Command("menu"))
async def menu_command(message: Message):
    user_id = message.from_user.id
    sub = await check_subscription(message.bot, user_id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при команде /menu")
            return
        return

    user = await get_user(user_id)
    queue_total = await get_length_queue_today()
    user_queue = await get_queue_length_today_for_user(user_id)
    level_names = {1: "первый", 2: "второй", 3: "третий"}
    level_prices = {
        1: "12$/час",
        2: "14$/час",
        3: "16$/час",
    }
    level_name = level_names.get(user["level"], "неизвестный")
    level_price = level_prices.get(user["level"], "-")
    status = await get_bot_state()

    now = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y – %H:%M:%S")

    text = (
        "*🦄 WhatsRent | Office: Главное меню*\n\n"
        f"╔ Статус работы: *{'Работает' if status else 'Остановлен'}*\n"
        f"╠ Баланс: *{user['balance']:.1f}$* `(~{user['balance'] * 100:.1f}₽)`\n"
        f"╠ Уровень: *{level_name}* `({level_price})`\n"
        f"╚ Варны: *{user['warns']:.1f}/5* `(5 варнов = бан)`\n\n"
        f"╔ Общая очередь: *{queue_total}* [(посмотреть)](https://t.me/{(await message.bot.get_me()).username}?start=GetQueue)\n"
        f"╠ Ваши сегодняшние номера: *{user['rented_today']}*\n"
        f"╚ Ваши номера в очереди: *{user_queue}*\n\n"
        f"   `({now})`"
    )

    try:
        await message.answer(
            text,
            reply_markup=main_menu,
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при команде /menu")
        return

@router.message(Command("queue"))
async def queue_command(message: Message):
    user_id = message.from_user.id
    sub = await check_subscription(message.bot, user_id)

    if not sub:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Подписаться", url=SUBSCRIBTION_CHAT_INVITE_LINK
                    )
                ]
            ]
        )
        try:
            await message.answer(
                text="Для начала работы вам необходимо подписаться на наш новостной канал.",
                reply_markup=keyboard,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {user_id} заблокировал бота при команде /queue")
            return
        return

    user = await get_user(user_id)

    today = datetime.now(ZoneInfo("Europe/Moscow"))
    queue = await get_queue(today, "pending")

    if not queue:
        text = (
            "📋 *На данный момент очередь пуста*\n\n"
            f"`({today.strftime('%d.%m.%Y – %H:%M:%S')})`"
        )
    else:
        lines = [f"📋 *Сейчас в очереди – {len(queue)} номер*"]
        for i, row in enumerate(queue, 1):
            phone = row["phone"]
            start = datetime.fromisoformat(row["add_time"]).replace(
                tzinfo=ZoneInfo("Europe/Moscow")
            )
            diff = today - start

            days = diff.days
            hours, remainder = divmod(diff.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)

            duration_parts = []
            if days > 0:
                duration_parts.append(f"{days}д.")
            if hours > 0:
                duration_parts.append(f"{hours}ч.")
            if minutes > 0:
                duration_parts.append(f"{minutes}м.")
            if seconds > 0:
                duration_parts.append(f"{seconds}с.")

            duration = " ".join(duration_parts) if duration_parts else "только что"

            index_or_x = "✖️" if row["user_id"] == message.from_user.id else str(i)
            masked = mask_phone(
                phone, is_owner=(row["user_id"] == message.from_user.id)
            )
            lines.append(f"{index_or_x}. `{masked}` — *{duration}*")

        lines.append(f"\n`({today.strftime('%d.%m.%Y – %H:%M:%S')})`")
        text = "\n".join(lines)

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏠 Главное меню", callback_data="welcome_start"
                ),
                InlineKeyboardButton(text="🔁 Обновить", callback_data="refresh_queue"),
            ]
        ]
    )

    try:
        await message.answer(text, reply_markup=markup, parse_mode="Markdown")
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при команде /queue")
        return