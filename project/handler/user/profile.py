from datetime import datetime
import random
from aiogram import Router, F
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    Message,
    InlineKeyboardButton,
    CopyTextButton,
)
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from md2tgmd import escape
from data.users import get_user, get_user_history, take_balance
from data.admin import get_bot_state
from utils import format_phone_number, get_chat_id_from_url
from data.chats import get_all_chats_vers
from aiogram.fsm.state import StatesGroup, State

router = Router()


@router.callback_query(F.data == "profile")
async def profile_callback(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    user = await get_user(user_id)

    level_names = {1: "Первый", 2: "Второй", 3: "Третий"}

    level_prices = {
        1: "12$/час",
        2: "14$/час",
        3: "16$/час",
    }

    text = (
        "**🦄 WhatsRent | Office: Профиль пользователя**\n\n"
        f"╔ Заработано: **{user['total_balance']:.1f}$** `(~{user['total_balance'] * 100:.1f}₽)`\n"
        f"╠ Баланс: **{user['balance']:.1f}$** `(~{user['balance'] * 100:.1f}₽)`\n"
        f"╠ Уровень: **{level_names.get(user['level'], 'неизвестно')}** `({level_prices.get(user['level'], '-')})`\n"
        f"╠ Апелляций в рассмотрении: **0**\n"
        f"╚ Арендовано: **{user['rented_today']}** номеров"
    )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👥 Реф. система", callback_data="referral"),
                InlineKeyboardButton(
                    text="📄 Список номеров", callback_data="my_numbers"
                ),
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="welcome_start"),
                InlineKeyboardButton(text="💸 Выплата", callback_data="withdraw"),
            ],
        ]
    )

    await callback_query.message.edit_text(
        escape(text), reply_markup=markup, parse_mode="MarkdownV2"
    )
    await callback_query.answer()


@router.callback_query(F.data == "referral")
async def referral_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = await get_user(user_id)

    link = f"t.me/{(await callback.bot.get_me()).username}?start=r{user_id}"
    earned_rub = user["referral_earned"] * 100

    text = (
        "👥 **Реферальная программа**\n\n"
        "> 💕 **Как это работает?**\n"
        "> — После того как **пользователь зарегистрируется** по вашей ссылке, вы будете **получать 10%** от любого его дохода `(сдача WhatsApp, конкурс, реферальная программа и т.д.)`\n"
        f"👥 Приглашено — **{user['referrals_count']} чел**.\n"
        f"💰 Заработано — **{user['referral_earned']:.1f}$** `(~{earned_rub:.0f}₽)`\n"
        f"🔗 Ваша ссылка — `{link}`"
    )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="profile"),
                InlineKeyboardButton(
                    text="Скопировать", copy_text=CopyTextButton(text=link)
                ),
            ],
        ]
    )

    await callback.message.edit_text(
        escape(text), reply_markup=markup, parse_mode="MarkdownV2"
    )
    await callback.answer()


@router.callback_query(F.data == "my_numbers")
async def my_numbers_callback(callback: CallbackQuery):
    user_id = callback.from_user.id

    numbers = await get_user_history(user_id)

    if not numbers:
        text = (
            "ℹ️ *На данный момент список пуст, но вы можете это исправить!*\n\n"
            "⚡️ Сдайте свой *WhatsApp аккаунт* в аренду `/menu → сдать аккаунт`"
        )
    else:
        lines = ["📱 *История ваших номеров:*"]
        for i, row in enumerate(numbers, 1):
            phone = row["phone"]
            try:
                date = datetime.fromisoformat(row["timedate"])
                time_str = date.strftime("%d.%m.%Y – %H:%M:%S")
            except ValueError:
                time_str = row["timedate"]
            lines.append(f"{i}. `{format_phone_number(phone)}` — {time_str}")
        text = "\n".join(lines)

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="profile")]
        ]
    )

    await callback.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    await callback.answer()


class AdminStates(StatesGroup):
    awaiting_check = State()


@router.callback_query(F.data == "withdraw")
async def withdraw_callback(callback: CallbackQuery, state: FSMContext):
    if not await get_bot_state():
        await callback.answer("⛔️ Бот отключен.")
        return

    user_id = callback.from_user.id
    user = await get_user(user_id)

    balance = float(user.get("balance", 0))

    if balance < 5:
        await callback.answer("❗️Вывод доступен от 5$.")
        return

    chats = await get_all_chats_vers()
    random_chat_url = random.choice(chats)
    chat_id = await get_chat_id_from_url(callback.bot, random_chat_url)

    if not chat_id:
        await callback.answer("⚠️ Ошибка при выборе чата. Попробуйте позже.")
        return

    username = callback.from_user.username or f"id{user_id}"

    await callback.bot.send_message(
        chat_id=chat_id,
        text=(
            f"💸 Пользователь [@{username}](https://t.me/{username}) запросил вывод *{balance}$*.\n"
            "Выдаём чек?"
        ),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✅ Да",
                        callback_data=f"withdraw_accept:{user_id}:{balance}",
                    ),
                    InlineKeyboardButton(
                        text="❌ Нет", callback_data=f"withdraw_reject:{user_id}"
                    ),
                ]
            ]
        ),
    )

    await callback.answer("Заявка отправлена. Ожидайте ответа модерации.")
    await callback.message.edit_text(
        "⏳ Заявка на вывод отправлена. Ожидайте одобрения."
    )


@router.callback_query(F.data.startswith("withdraw_accept:"))
async def withdraw_accept(callback: CallbackQuery, state: FSMContext):
    _, user_id_str, amount_str = callback.data.split(":")
    user_id = int(user_id_str)
    amount = float(amount_str)

    await callback.message.edit_text(
        f"✅ Вывод на сумму *{amount}$* одобрен. Ожидаем чек от администратора.",
        parse_mode="Markdown",
    )

    await take_balance(user_id, amount)

    await state.set_state(AdminStates.awaiting_check)
    await state.update_data(send_to=user_id, amount=amount)

    await callback.message.answer(
        f"🧾 Пожалуйста, отправьте чек на сумму *{amount}$*, который нужно переслать пользователю.",
        parse_mode="Markdown",
    )


@router.callback_query(F.data.startswith("withdraw_reject:"))
async def withdraw_reject(callback: CallbackQuery):
    user_id = int(callback.data.split(":")[1])

    await callback.message.edit_text("❌ Вывод отклонён.")
    await callback.bot.send_message(
        chat_id=user_id, text="🚫 Заявка на вывод была отклонена модератором."
    )


@router.message(AdminStates.awaiting_check)
async def handle_check_forward(message: Message, state: FSMContext):
    data = await state.get_data()
    send_to = data.get("send_to")
    amount = data.get("amount")

    if not send_to:
        await message.answer("❌ Ошибка: получатель не найден.")
        return

    await message.copy_to(chat_id=send_to)

    await message.answer(
        f"✅ Чек на сумму *{amount}$* отправлен пользователю.", parse_mode="Markdown"
    )
    await state.clear()
