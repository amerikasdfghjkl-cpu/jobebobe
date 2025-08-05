import re
from aiogram import Router, F
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    InputMediaPhoto,
)
from aiogram.exceptions import TelegramForbiddenError  # Добавлено
from md2tgmd import escape
from datetime import datetime
from zoneinfo import ZoneInfo
from utils import (
    formating_message_to_url,
    increment_last_digit_in_url,
    format_phone_number,
)
from data.chats import get_chat
from data.queue import (
    get_phone_info,
    get_queue,
    update_start_time,
    set_type,
    pop_from_queue,
    fetch_and_lock_pending_phone,
)
from data.messages import get_message
from data.users import get_user, warn_user, add_balance, add_referral_earned
from data.admin import get_bot_state
from config import LEVELS
from logger import setup_logger  # Добавлено

logger = setup_logger("bot")  # Инициализация логгера

router = Router()

class PhotoState(StatesGroup):
    waiting_for_photo = State()

async def is_waiting_state(message: Message, state: FSMContext):
    return await state.get_state() is not None

@router.message(is_waiting_state)
async def block_all_if_waiting(message: Message, state: FSMContext):
    url = formating_message_to_url(message)
    chat = await get_chat(url)

    if not chat:
        return

    if await get_bot_state() == False:
        try:
            await message.answer("⛔️ Бот временно отключён.")
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при попытке уведомления об отключении")
            return
        return

    data = await state.get_data()
    expected_url = data.get("expected_url")

    if not message.reply_to_message:
        try:
            await message.answer(
                f"⚠️ Сначала завершите предыдущее действие.\n\n"
                f"📸 *Отправьте фотографию ответом* на [это сообщение]({expected_url}).",
                parse_mode="Markdown",
                disable_web_page_preview=True,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при попытке уведомления о завершении действия")
            return
        return

    url = message.reply_to_message.get_url()

    if url != expected_url:
        try:
            await message.answer(
                f"⚠️ Вы должны ответить фотографией *на нужное сообщение*.\n\n"
                f"👉 Правильное сообщение: [перейти]({expected_url})",
                parse_mode="Markdown",
                disable_web_page_preview=True,
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при попытке уведомления о правильном сообщении")
            return
        return

    return await photo_handler(message, state)

@router.message(StateFilter(PhotoState.waiting_for_photo), F.photo)
async def photo_handler(message: Message, state: FSMContext):
    url = formating_message_to_url(message)
    chat = await get_chat(url)

    if not chat:
        return

    if await get_bot_state() == False:
        try:
            await message.answer("⛔️ Бот временно отключён.")
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при попытке уведомления об отключении")
            return
        return

    if not message.reply_to_message or not message.reply_to_message.text:
        return

    data = await state.get_data()
    phone = data.get("phone")
    phone_info = await get_phone_info(phone)
    msg = await get_message(phone_info["user_id"])
    photo = message.photo[-1]

    try:
        await message.bot.edit_message_media(
            chat_id=phone_info["user_id"],
            message_id=msg["message_id"],
            media=InputMediaPhoto(
                media=photo.file_id,
                caption="✅ *Код был передан пользователю!*",
                parse_mode="Markdown",
            ),
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🏠 Главное меню", callback_data="welcome_start"
                        )
                    ]
                ]
            ),
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при попытке редактирования сообщения")
        try:
            await message.bot.send_photo(
                chat_id=phone_info["user_id"],
                photo=photo.file_id,
                caption="✅ *Код был передан пользователю!*",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="🏠 Главное меню", callback_data="welcome_start"
                            )
                        ]
                    ]
                ),
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при попытке отправки фото")
            return
    except Exception:
        try:
            await message.bot.delete_message(
                chat_id=phone_info["user_id"], message_id=msg["message_id"]
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при попытке удаления сообщения")
            pass
        try:
            await message.bot.send_photo(
                chat_id=phone_info["user_id"],
                photo=photo.file_id,
                caption="✅ *Код был передан пользователю!*",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="🏠 Главное меню", callback_data="welcome_start"
                            )
                        ]
                    ]
                ),
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при попытке отправки фото")
            return

    text = (
        f"📦 *Код отправлен!*\n\n"
        f"👤 Пользователь — [{phone_info['username']}](https://t.me/{phone_info['username']})\n"
        f"📞 Номер телефона — `{format_phone_number(phone)}`\n\n"
        "✅ Выберите дальнейшее действие:"
    )
    reply_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Встал", callback_data=f"stood:{phone}"),
                InlineKeyboardButton(
                    text="🚫 Не встал", callback_data=f"fallen:{phone}"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💬 Написать пользователю",
                    url=f"https://t.me/{phone_info['username']}",
                )
            ],
        ]
    )

    try:
        await message.bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.reply_to_message.message_id,
            text=text,
            parse_mode="Markdown",
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при редактировании сообщения")
        return

    # Удаление сообщения отключено, чтобы избежать неожиданного поведения
    # await message.delete()
    await state.clear()

@router.message(lambda msg: msg.text and msg.text.lower() == "номер")
async def handle_number(message: Message, state: FSMContext):
    url = formating_message_to_url(message)
    chat = await get_chat(url)

    if not chat:
        return

    if await get_bot_state() is False:
        try:
            await message.answer("⛔️ Бот временно отключён.")
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при запросе номера")
            return
        return

    phone = await fetch_and_lock_pending_phone()

    if not phone:
        text = (
            "📭 *Очередь пуста*\n\n"
            "Сейчас нет доступных номеров.\n"
            "Пожалуйста, подождите, пока другие пользователи добавят свои номера."
        )
        try:
            await message.answer(text, parse_mode="Markdown", disable_web_page_preview=True)
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при уведомлении о пустой очереди")
            return
        return

    text = (
        "📸 *Отправьте фотографию с кодом* в ответ на это сообщение:\n\n"
        f"👤 Пользователь: [{phone['username']}](https://t.me/{phone['username']})\n"
        f"📞 Телефон: `{format_phone_number(phone['phone'])}`\n\n"
        "⚠️ Если сразу появляется ошибка — попробуйте отправить *QR-код*."
    )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚫 Отменить номер",
                    callback_data=f"cancel_phone:{phone['phone']}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="💬 Написать пользователю",
                    url=f"https://t.me/{phone['username']}",
                )
            ],
        ]
    )

    try:
        await message.answer(
            text,
            parse_mode="Markdown",
            disable_web_page_preview=True,
            reply_markup=markup,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {message.from_user.id} заблокировал бота при запросе номера")
        return

    await state.set_state(PhotoState.waiting_for_photo)
    await state.update_data(
        expected_url=f"{increment_last_digit_in_url(message.get_url())}",
        phone=phone["phone"],
    )

@router.callback_query(F.data.startswith("fallen:"))
async def fallen_callback_handler(callback_query: CallbackQuery):
    url = formating_message_to_url(callback_query.message)
    chat = await get_chat(url)

    if not chat:
        return

    if await get_bot_state() is False:
        await callback_query.answer("⛔️ Бот временно отключён.")
        return

    phone = callback_query.data.split(":")[1]
    phone_info = await get_phone_info(phone)
    message = await get_message(phone_info["user_id"])
    user = await get_user(phone_info["user_id"])

    await set_type(phone, "fallen")
    await warn_user(phone_info["user_id"], 0.5, "add")

    try:
        await callback_query.bot.send_message(
            chat_id=phone_info["user_id"],
            text=(
                "⚠️ *Номер не был зафиксирован в течение часа!*\n\n"
                "🔔 Вы получили предупреждение.\n"
                f"📛 Текущий варн: *{user['warns'] + 0.5}/5* `(+0.5)`\n\n"
                "❗️ При достижении 5 предупреждений возможна блокировка."
            ),
            parse_mode="Markdown",
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при уведомлении о предупреждении")
        pass

    text = (
        "🚫 *НОМЕР НЕ ВСТАЛ*\n\n"
        f"👤 Пользователь: [{phone_info['username']}](https://t.me/{phone_info['username']})\n"
        f"📞 Телефон: `{format_phone_number(phone)}`\n\n"
        "📌 Запросите новый номер с помощью команды — *номер*"
    )

    reply_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💬 Написать пользователю",
                    url=f"https://t.me/{phone_info['username']}",
                )
            ]
        ]
    )

    try:
        await callback_query.message.edit_text(
            text=text,
            parse_mode="Markdown",
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback_query.from_user.id} заблокировал бота при обработке fallen")
        return
    await callback_query.answer()

@router.callback_query(F.data.startswith("stood:"))
async def stood_callback_handler(callback_query: CallbackQuery):
    url = formating_message_to_url(callback_query.message)
    chat = await get_chat(url)

    if not chat:
        return

    if await get_bot_state() is False:
        await callback_query.answer("⛔️ Бот временно отключён.")
        return

    phone = callback_query.data.split(":")[1]
    phone_info = await get_phone_info(phone)

    text = (
        "✅ *НОМЕР УСПЕШНО ВСТАЛ!*\n\n"
        f"👤 Пользователь: [{phone_info['username']}](https://t.me/{phone_info['username']})\n"
        f"📞 Телефон: `{format_phone_number(phone)}`\n\n"
        "🔁 Запросите новый номер командой — *номер*"
    )

    try:
        await callback_query.message.edit_text(
            text=text,
            parse_mode="Markdown",
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Слет", callback_data=f"slet:{phone}")],
                    [
                        InlineKeyboardButton(
                            text="💬 Написать пользователю",
                            url=f"https://t.me/{phone_info['username']}",
                        )
                    ],
                ]
            ),
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback_query.from_user.id} заблокировал бота при обработке stood")
        return
    await callback_query.answer()

    await update_start_time(
        phone,
        datetime.now(ZoneInfo("Europe/Moscow")).isoformat(),
        "working",
    )

    try:
        await callback_query.bot.send_message(
            chat_id=phone_info["user_id"],
            text="✅ *Ваш номер успешно встал!*\n\nПродолжайте работу 👇",
            parse_mode="Markdown",
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🏠 Главное меню", callback_data="welcome_start"
                        ),
                        InlineKeyboardButton(
                            text="📤 Сдать аккаунт", callback_data="submit_account"
                        ),
                    ]
                ]
            ),
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при уведомлении о stood")
        pass

@router.callback_query(F.data.startswith("cancel_phone:"))
async def cancel_phone_handler(callback_query: CallbackQuery):
    url = formating_message_to_url(callback_query.message)
    chat = await get_chat(url)

    if not chat:
        return

    if await get_bot_state() is False:
        await callback_query.answer("⛔️ Бот временно отключён.")
        return

    phone = callback_query.data.split(":")[1]
    phone_info = await get_phone_info(phone)
    message = await get_message(phone_info["user_id"])

    await set_type(phone, "cancelled")

    try:
        await callback_query.message.edit_text(
            text=(
                "🚫 *НОМЕР ОТМЕНЁН*\n\n"
                f"👤 Пользователь: [{phone_info['username']}](https://t.me/{phone_info['username']})\n"
                f"📞 Телефон: `{format_phone_number(phone)}`\n\n"
                "📌 Запросите новый номер командой — *номер*"
            ),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback_query.from_user.id} заблокировал бота при отмене номера")
        return
    await callback_query.answer()

    await warn_user(phone_info["user_id"], 0.5, "add")
    user = await get_user(phone_info["user_id"])

    try:
        await callback_query.bot.edit_message_text(
            chat_id=phone_info["user_id"],
            message_id=message["message_id"],
            text=(
                "⚠️ *Вы отменили номер!*\n\n"
                "❗️ Это нарушение правил, и вы получаете предупреждение.\n"
                f"📛 Текущий варн: *{user['warns']}/5* `(+0.5)`\n\n"
                "После 5 предупреждений ваш доступ может быть заблокирован."
            ),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при уведомлении об отмене номера")
        pass

@router.callback_query(F.data.startswith("slet:"))
async def slet_handler(callback_query: CallbackQuery):
    if await get_bot_state() is False:
        await callback_query.answer("⛔️ Бот временно отключён.")
        return

    url = formating_message_to_url(callback_query.message)
    chat = await get_chat(url)
    if not chat:
        return

    phone = callback_query.data.split(":")[1]
    phone_info = await get_phone_info(phone)
    user_info = await get_user(phone_info["user_id"])

    now = datetime.now(ZoneInfo("Europe/Moscow"))
    start_time = datetime.fromisoformat(phone_info["start_time"]).replace(
        tzinfo=ZoneInfo("Europe/Moscow")
    )
    work_time_seconds = (now - start_time).total_seconds()

    await set_type(phone, "sleted")

    if work_time_seconds >= 3600:
        level = user_info["level"]
        price_hour = LEVELS[level - 1]["price_hour"]

        await set_type(phone, "finished")
        await add_balance(phone_info["user_id"], price_hour)

        referrer_id = user_info.get("referrer_id")
        if referrer_id:
            refer_bonus = round(price_hour * 0.10, 2)

            await add_balance(referrer_id, refer_bonus)
            await add_referral_earned(referrer_id, refer_bonus)

            try:
                await callback_query.bot.send_message(
                    chat_id=referrer_id,
                    text=(
                        "🎉 *Реферальный бонус!*\n\n"
                        f"👤 Пользователь: @{user_info['username']}\n"
                        f"💸 Бонус: *{refer_bonus:.2f}$* (~*{refer_bonus * 100:.0f}₽*)\n\n"
                        "Спасибо за приглашение нового участника!"
                    ),
                    parse_mode="Markdown",
                )
            except TelegramForbiddenError:
                logger.warning(f"Пользователь {referrer_id} заблокировал бота при отправке реферального бонуса")
                pass

        try:
            await callback_query.bot.send_message(
                chat_id=phone_info["user_id"],
                text=(
                    "✅ *Номер успешно отстоен!*\n\n"
                    f"💵 Начислено: *{price_hour:.2f}$*  (~*{price_hour * 100:.0f}₽*)\n"
                    f"📈 Уровень: *{level}*\n\n"
                    "Спасибо за участие!"
                ),
                parse_mode="Markdown",
            )
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {phone_info['user_id']} заблокировал бота при уведомлении о завершении")
            pass

    try:
        await callback_query.message.edit_text(
            text=(
                "⚠️ *НОМЕР СЛЕТЕЛ*\n\n"
                f"👤 Пользователь: [{phone_info['username']}](https://t.me/{phone_info['username']})\n"
                f"📞 Телефон: `{format_phone_number(phone)}`\n\n"
                "🔄 Запросите новый номер командой — *номер*"
            ),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except TelegramForbiddenError:
        logger.warning(f"Пользователь {callback_query.from_user.id} заблокировал бота при обработке slet")
        return

    await callback_query.answer()