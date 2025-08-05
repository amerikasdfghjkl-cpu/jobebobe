from datetime import datetime
from zoneinfo import ZoneInfo
from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramForbiddenError  # Добавлено
from config import LEVELS
from data.users import get_user, warn_user, add_user_history
from data.queue import get_length_queue_today, remove_from_queue, add_to_queue
from data.messages import add_message
from aiogram.filters.callback_data import CallbackData
from data.admin import get_bot_state
from utils import format_phone_number
from logger import setup_logger  # Добавлено

logger = setup_logger("bot")  # Инициализация логгера

class TariffFactory(CallbackData, prefix="tariff"):
    type: str
    phone: str

class CancelFactory(CallbackData, prefix="cancel"):
    phone: str

class SubmitNumber(StatesGroup):
    waiting_for_number = State()

router = Router()

@router.callback_query(F.data == "submit_account")
async def submit_account(callback_query: CallbackQuery, state: FSMContext):
    if not await get_bot_state():
        await callback_query.answer("Бот остановлен")
        return

    text = (
        "*🔢 Введите номер телефона привязанный к WhatsApp:*\n\n"
        "*(🇷🇺/🇰🇿) Мы принимаем* только *русские* и *казахские номера*, другие *не подойдут*."
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="welcome_start")]
        ]
    )

    await state.set_state(SubmitNumber.waiting_for_number)
    await state.update_data(message_id=callback_query.message.message_id)
    try:
        await callback_query.message.edit_text(
            text, reply_markup=markup, parse_mode="Markdown"
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback_query.from_user.id} заблокировал бота при попытке сдачи аккаунта")
        return

@router.message(StateFilter(SubmitNumber.waiting_for_number))
async def handle_number_input(message: Message, state: FSMContext):
    data = await state.get_data()
    message_id = data.get("message_id")
    phone = message.text.strip()

    formatted_phone = format_phone_number(phone)

    if not formatted_phone:
        # Удаление сообщения отключено, чтобы избежать неожиданного поведения
        error_text = (
            "*❌ Вы ввели номер телефона неправильно! Попробуйте снова:*\n"
            "☎️ Пример – `+7 987 654 3210`\n"
            "*(🇷🇺/🇰🇿) Мы принимаем* только *русские* и *казахские номера*, другие *не подойдут*."
        )
        try:
            await message.bot.edit_message_text(
                text=error_text,
                chat_id=message.chat.id,
                message_id=message_id,
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="⬅️ Назад", callback_data="welcome_start"
                            )
                        ]
                    ]
                ),
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при вводе номера")
            return
        return

    await state.clear()

    user = await get_user(message.from_user.id)
    level_data = next((lvl for lvl in LEVELS if lvl["level"] == user["level"]), None)

    if not level_data:
        try:
            await message.answer("⚠️ Не удалось получить данные о тарифах.")
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при попытке ответа о тарифах")
            return
        return

    text = (
        "💲 *Выберите тарификацию:*\n\n"
        f"☎️ Номер телефона –\n`{formatted_phone}`\n"
        "ℹ️ *Доступные тарифы* зависят от *вашего уровня* `(подробнее: /help)`"
    )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{level_data['price_hour']}$ / час",
                    callback_data=TariffFactory(type="hour", phone=phone).pack(),
                ),
                InlineKeyboardButton(text="⬅️ Назад", callback_data="welcome_start"),
            ],
        ]
    )

    try:
        await message.bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message_id,
            text=text,
            parse_mode="Markdown",
            reply_markup=markup,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при выборе тарифа")
        return

@router.callback_query(TariffFactory.filter())
async def process_tariff_choice(
    callback_query: CallbackQuery, callback_data: TariffFactory
):
    phone = callback_data.phone
    user_id = callback_query.from_user.id
    formatted_phone = format_phone_number(phone)
    await callback_query.answer()

    user = await get_user(user_id)
    level = user["level"]
    level_rate = LEVELS[level - 1]["price_hour"]

    await add_to_queue(
        user_id=user_id,
        username=callback_query.from_user.username,
        phone=phone,
        add_time=datetime.now(ZoneInfo("Europe/Moscow")),
        type="pending",
        rate=level_rate,
    )
    await add_user_history(user_id, phone)
    await add_message(chat_id=user_id, message_id=callback_query.message.message_id)

    queue = await get_length_queue_today()

    text = (
        "✅ *Ваш номер был успешно добавлен в очередь*\n\n"
        f"👥 Общая очередь – `{queue}` ([посмотреть](https://t.me/{(await callback_query.bot.get_me()).username}?start=GetQueue))\n"
        f"☎️ Номер телефона – `{formatted_phone}`\n\n"
        "⚠️ Если вы *не в состоянии* ввести код `(например: нету времени)`, "
        "то вы можете *отменить номер*."
    )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Отменить номер",
                    callback_data=CancelFactory(phone=phone).pack(),
                )
            ],
        ]
    )

    try:
        await callback_query.message.edit_text(
            text, parse_mode="Markdown", reply_markup=markup
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при добавлении номера в очередь")
        return

@router.callback_query(CancelFactory.filter())
async def cancel_account_callback(
    callback_query: CallbackQuery, callback_data: CancelFactory
):
    phone = callback_data.phone
    user_id = callback_query.from_user.id

    await remove_from_queue(phone)
    await warn_user(user_id, 0.5, "add")
    user = await get_user(user_id)

    text = (
        "*❌ Вы отменили номер*\n\n"
        f"🚫 Варны – *{user['warns']}/5* (+0.5)\n"
        f"☎️ Номер телефона – `{format_phone_number(phone)}`\n\n"
        "ℹ️ Если вы *получите больше пяти варнов*, то вы больше не *сможете работать* с нами."
    )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏠 Главное меню", callback_data="welcome_start"
                )
            ]
        ]
    )

    try:
        await callback_query.message.edit_text(
            text, parse_mode="Markdown", reply_markup=markup
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {user_id} заблокировал бота при отмене номера")
        return