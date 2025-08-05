from aiogram import Router, F
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)
import re
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.enums.parse_mode import ParseMode
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest
from data.admin import get_admins, get_bot_state, set_bot_state, admin_control
from data.chats import (
    get_all_chats,
    remove_all_chats,
    add_chat,
    remove_chat_by_id,
    add_chat_vers,
    get_all_chats_vers,
    remove_all_chats_vers,
)
from data.users import get_user, add_balance, take_balance, warn_user, get_users
from md2tgmd import escape

router = Router()


class AddChat(StatesGroup):
    waiting_for_url = State()


class BroadcastState(StatesGroup):
    menu = State()
    waiting_text = State()
    confirm = State()
    info_back_to_menu = State()
    info_back_to_confirm = State()

async def keyboard_panel():
    status = await get_bot_state()
    status_text = "🟢 Бот активен" if status else "🔴 Бот остановлен"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=f"{status_text} ⚙", callback_data="toggle_bot_status")
            ],
            [
                InlineKeyboardButton(text="👨‍💻 Настройки вбиверов", callback_data="admin_settings")
            ],
            [
                InlineKeyboardButton(text="💸 Настройки вывода", callback_data="withdraw_settings")
            ],
        ]
    )



@router.message(Command("admin_panel"))
async def admin_panel(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    markup = await keyboard_panel()

    text = (
        "**🛠 Админ-панель**\n\n"
        "Выберите **действие из кнопок** ниже или **воспользуйтесь командами**:\n"
        "**🔸 Варны**\n"
        "> `/warn user_id count причина`\n"
        "> Выдаёт варн пользователю.\n"
        "> _Пример:_ `/warn 123456789 0.5 токсик`\n"
        "> _count_ — от **0.1** до **1.0**, причина — _произвольный текст_.\n\n"
        "> `/unwarn user_id count`\n"
        "> Снимает варны у пользователя.\n"
        "> _Пример:_ `/unwarn 123456789 0.5`\n"
        "> _count_ — от **0.1** до **5.0**.\n\n"
        "**💰 Баланс**\n"
        "> `/give_money user_id amount`\n"
        "> Выдаёт деньги пользователю.\n"
        "> _Пример:_ `/give_money 123456789 10.5`\n"
        "> _amount_ — от **0.1** до ∞.\n\n"
        "> `/take_money user_id amount`\n"
        "> Забирает деньги у пользователя.\n"
        "> _Пример:_ `/take_money 123456789 5.0`\n"
        "> _amount_ — от **0.1** до текущего баланса.\n\n"
        "**📢 Рассылка**\n"
        "> `/broadcast ваше сообщение`\n"
        "> Рассылает сообщение **всем пользователям**.\n"
        "> _Пример:_ `/broadcast Привет! Мы обновили бота ✅`\n\n"
        "**👑 Админы**\n"
        "> `/add_admin user_id`\n"
        "> Назначает администратора.\n"
        "> _Пример:_ `/add_admin 123456789`\n\n"
        "> `/remove_admin user_id`\n"
        "> Удаляет администратора.\n"
        "> _Пример:_ `/remove_admin 123456789`"
    )

    await message.answer(
        escape(text),
        parse_mode="MarkdownV2",
        reply_markup=markup,
    )


@router.callback_query(F.data == "admin_panel")
async def admin_panel_callback(callback: CallbackQuery):
    admins = await get_admins()
    user_id = callback.from_user.id
    if user_id not in admins:
        await callback.answer("У вас нет доступа")
        return
    await callback.answer()

    markup = await keyboard_panel()

    text = (
        "**🛠 Админ-панель**\n\n"
        "Выберите **действие из кнопок** ниже или **воспользуйтесь командами**:\n"
        "**🔸 Варны**\n"
        "> `/warn user_id count причина`\n"
        "> Выдаёт варн пользователю.\n"
        "> _Пример:_ `/warn 123456789 0.5 токсик`\n"
        "> _count_ — от **0.1** до **1.0**, причина — _произвольный текст_.\n\n"
        "> `/unwarn user_id count`\n"
        "> Снимает варны у пользователя.\n"
        "> _Пример:_ `/unwarn 123456789 0.5`\n"
        "> _count_ — от **0.1** до **5.0**.\n\n"
        "**💰 Баланс**\n"
        "> `/give_money user_id amount`\n"
        "> Выдаёт деньги пользователю.\n"
        "> _Пример:_ `/give_money 123456789 10.5`\n"
        "> _amount_ — от **0.1** до ∞.\n\n"
        "> `/take_money user_id amount`\n"
        "> Забирает деньги у пользователя.\n"
        "> _Пример:_ `/take_money 123456789 5.0`\n"
        "> _amount_ — от **0.1** до текущего баланса.\n\n"
        "**📢 Рассылка**\n"
        "> `/broadcast ваше сообщение`\n"
        "> Рассылает сообщение **всем пользователям**.\n"
        "> _Пример:_ `/broadcast Привет! Мы обновили бота ✅`\n\n"
        "**👑 Админы**\n"
        "> `/add_admin user_id`\n"
        "> Назначает администратора.\n"
        "> _Пример:_ `/add_admin 123456789`\n\n"
        "> `/remove_admin user_id`\n"
        "> Удаляет администратора.\n"
        "> _Пример:_ `/remove_admin 123456789`"
    )

    await callback.message.edit_text(
        escape(text),
        parse_mode="MarkdownV2",
        reply_markup=markup,
    )


@router.callback_query(F.data == "toggle_bot_status")
async def toggle_bot_status_callback(callback: CallbackQuery):
    status = await get_bot_state()
    new_status = not status
    await set_bot_state(new_status)

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass

    new_markup = await keyboard_panel()
    await callback.message.edit_reply_markup(reply_markup=new_markup)

    await callback.answer(
        "✅ Бот запущен" if new_status else "❌ Бот остановлен", show_alert=False
    )


@router.callback_query(F.data == "admin_settings")
async def admin_settings_callback(callback: CallbackQuery):
    admins = await get_admins()
    user_id = callback.from_user.id
    if user_id not in admins:
        await callback.answer("У вас нет доступа")
        return

    chats = await get_all_chats()

    if not chats:
        text = "📭 Сейчас в базе нет добавленных чатов."
        buttons = []
    else:
        text = "📚 Список привязанных чатов:"
        buttons = [
            [InlineKeyboardButton(text=chat["url"], callback_data=f"chat_{chat['id']}")]
            for chat in chats
        ]

    buttons.append(
        [
            InlineKeyboardButton(text="➕ Добавить", callback_data="add_chat"),
            InlineKeyboardButton(
                text="🗑 Удалить все", callback_data="remove_all_chats"
            ),
        ]
    )
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")])

    await callback.message.edit_text(
        text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("chat_"))
async def selected_chat_callback(callback: CallbackQuery):
    chat_id = int(callback.data.split("_")[1])

    buttons = [
        [
            InlineKeyboardButton(
                text="🗑 Удалить", callback_data=f"delete_chat_{chat_id}"
            )
        ],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_settings")],
    ]

    await callback.message.edit_text(
        f"Выбран чат с ID: `{chat_id}`",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("delete_chat_"))
async def delete_chat_callback(callback: CallbackQuery):
    chat_id = int(callback.data.split("_")[2])
    await remove_chat_by_id(chat_id)

    await callback.answer("✅ Чат удалён")
    await admin_settings_callback(callback)


@router.callback_query(F.data == "remove_all_chats")
async def remove_all_chats_callback(callback: CallbackQuery):
    await remove_all_chats()
    await callback.answer("✅ Все чаты удалены")
    await admin_settings_callback(callback)


@router.callback_query(F.data == "add_chat")
async def add_chat_callback(callback: CallbackQuery, state: FSMContext):
    admins = await get_admins()
    if callback.from_user.id not in admins:
        await callback.answer("⛔️ У вас нет доступа")
        return

    await callback.message.edit_text(
        "🔗 Отправьте ссылку на чат/топик, например:\n"
        "`https://t.me/somechannel/123` или `t.me/c/123456789/55`",
        parse_mode="Markdown",
    )
    await state.set_state(AddChat.waiting_for_url)


@router.message(AddChat.waiting_for_url)
async def process_chat_url(message: Message, state: FSMContext):
    url = message.text.strip()

    pattern = re.compile(
        r"^(https?:\/\/)?(t\.me\/c\/\d+\/\d+|t\.me\/[a-zA-Z0-9_]+\/?\d*)$"
    )

    if not pattern.match(url):
        await message.answer(
            "❌ Неверный формат ссылки. Пример: `https://t.me/c/123456789/1`",
            parse_mode="Markdown",
        )
        return

    url = re.sub(r"^https?:\/\/", "", url)

    await add_chat(url)
    await message.answer("✅ Чат добавлен в базу.")
    await state.clear()


@router.message(AddChat.waiting_for_url, F.text.lower() == "назад")
async def cancel_add_chat(message: Message, state: FSMContext):
    await message.answer("❌ Добавление отменено.")
    await state.clear()


@router.message(Command("warn"))
async def warn_cmd(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    args = message.text.split(maxsplit=3)
    if len(args) < 4:
        await message.answer("⚠️ Пример: /warn 123456789 0.5 Причина")
        return

    try:
        target_id = int(args[1])
        count = float(args[2])
        reason = args[3]
    except:
        await message.answer("❌ Неверные аргументы.")
        return

    user = await get_user(target_id)
    current = user.get("warns")
    new_count = min(current + count, 5)
    await warn_user(target_id, new_count, "add")

    await message.answer(f"✅ Варн выдан пользователю t.me/{target_id} (+{count})")

    try:

        text = (
            "⚠️ **Вы получили предупреждение!**\n\n"
            f"📄 **Причина:** {reason}\n"
            f"🔢 **Варны:** `{new_count}/5` **(+{count})**\n\n"
            "Пожалуйста, постарайтесь не нарушать правила в будущем."
        )

        await message.bot.send_message(
            target_id,
            escape(text),
            parse_mode="MarkdownV2",
        )
    except:
        pass


@router.message(Command("unwarn"))
async def unwarn_cmd(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    args = message.text.split(maxsplit=3)
    if len(args) < 4:
        await message.answer("⚠️ Пример: /unwarn 123456789 0.5 Причина")
        return

    try:
        target_id = int(args[1])
        count = float(args[2])
        reason = args[3]
    except:
        await message.answer("❌ Неверные аргументы.")
        return

    await warn_user(target_id, count, "take")

    user = await get_user(target_id)
    current = user.get("warns")

    await message.answer(f"✅ Варн снят с пользователя {target_id} (-{count})")

    try:
        text = (
            "✅ **С вас снято предупреждение!**\n\n"
            f"📄 **Причина:** {reason}\n"
            f"🔢 **Варны:** `{current}/5` **(-{count})**"
        )
        await message.bot.send_message(
            target_id,
            escape(text),
            parse_mode="MarkdownV2",
        )
    except:
        pass


@router.message(Command("add_admin"))
async def add_admin_cmd(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    args = message.text.split()
    if len(args) != 2 or not args[1].isdigit():
        await message.answer("⚠️ Пример: /add_admin 123456789")
        return

    new_admin_id = int(args[1])
    await admin_control(new_admin_id, "add")
    await message.answer(f"✅ Пользователь `{new_admin_id}` добавлен в администраторы.")


@router.message(Command("remove_admin"))
async def remove_admin_cmd(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    args = message.text.split()
    if len(args) != 2 or not args[1].isdigit():
        await message.answer("⚠️ Пример: /remove_admin 123456789")
        return

    admin_id = int(args[1])
    if admin_id == message.from_user.id:
        await message.answer("❌ Нельзя удалить самого себя.")
        return

    await admin_control(admin_id, "take")
    await message.answer(f"✅ Пользователь `{admin_id}` удалён из администраторов.")


@router.message(Command("give_money"))
async def give_money_cmd(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    args = message.text.split()
    if len(args) != 3 or not args[1].isdigit():
        await message.answer("⚠️ Пример: /give_money 123456789 10.5")
        return

    user_id = int(args[1])
    try:
        amount = float(args[2])
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Сумма должна быть числом больше 0.")
        return

    await add_balance(user_id, amount)
    await message.answer(
        f"✅ Пользователю `{user_id}` выдано `{amount}`$", parse_mode="Markdown"
    )


@router.message(Command("take_money"))
async def take_money_cmd(message: Message):
    admins = await get_admins()
    if message.from_user.id not in admins:
        await message.answer("⛔️ У вас нет доступа")
        return

    args = message.text.split()
    if len(args) != 3 or not args[1].isdigit():
        await message.answer("⚠️ Пример: /take_money 123456789 5.0")
        return

    user_id = int(args[1])
    try:
        amount = float(args[2])
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Сумма должна быть числом больше 0.")
        return

    success = await take_balance(user_id, amount)
    if success:
        await message.answer(
            f"✅ У пользователя `{user_id}` изъято `{amount}`$", parse_mode="Markdown"
        )
    else:
        await message.answer("❌ Недостаточно средств или пользователь не найден.")


info_text = """
<b>📚 Доступные HTML-теги для рассылки:</b>

<b>1. Жирный</b>
• Использование: <code>&lt;b&gt;текст&lt;/b&gt;</code>
• Результат: <b>текст</b>
• Описание: делает текст жирным.

<b>2. Курсив</b>
• Использование: <code>&lt;i&gt;текст&lt;/i&gt;</code>
• Результат: <i>текст</i>
• Описание: делает текст наклонным.

<b>3. Зачеркнутый</b>
• Использование: <code>&lt;s&gt;текст&lt;/s&gt;</code>
• Результат: <s>текст</s>
• Описание: перечёркивает текст.

<b>4. Подчеркнутый</b>
• Использование: <code>&lt;u&gt;текст&lt;/u&gt;</code>
• Результат: <u>текст</u>
• Описание: подчёркивает текст.

<b>5. Спойлер</b>
• Использование: <code>&lt;tg-spoiler&gt;текст&lt;/tg-spoiler&gt;</code>
• Результат: <tg-spoiler>текст</tg-spoiler>
• Описание: скрывает текст под спойлер.

<b>6. Ссылка</b>
• Использование: <code>&lt;a href="https://example.com"&gt;текст&lt;/a&gt;</code>
• Результат: <a href="https://example.com">текст</a>
• Описание: создаёт обычную ссылку.

<b>7. Упоминание пользователя</b>
• Использование: <code>&lt;a href="tg://user?id={user_id}"&gt;текст&lt;/a&gt;</code>
• Результат: <a href="tg://user?id={user_id}">{username}</a>
• Описание: создаёт упоминание любого пользователя по ID.

<b>8. Код (однострочный)</b>
• Использование: <code>&lt;code&gt;текст&lt;/code&gt;</code>
• Результат: <code>текст</code>
• Описание: отображает текст моноширинным шрифтом, при нажатии копируется.

<b>9. Код (многострочный)</b>
• Использование:
<pre>
&lt;pre&gt;
многострочный
текст
&lt;/pre&gt;
</pre>
• Результат:
<pre>
многострочный
текст
</pre>
• Описание: многострочный блок кода.

<b>10. Код с подсветкой</b>
• Использование:
<pre>
&lt;pre&gt;&lt;code class="language-python"&gt;
def hi():
    print("hi")
&lt;/code&gt;&lt;/pre&gt;
</pre>
• Результат:
<pre><code class="language-python">def hi():
    print("hi")</code></pre>
• Описание: блок кода с возможной подсветкой (не везде отображается).

<b>11. Цитата</b>
• Использование:
<code>&lt;blockquote&gt;текст&lt;/blockquote&gt;</code>
• Результат:
<blockquote>Цитата</blockquote>
• Описание: выделенный блок цитаты.

<b>12. Кастомный эмодзи (Premium)</b>
• Использование:
<code>&lt;tg-emoji emoji-id="ID"&gt;🙀&lt;/tg-emoji&gt;</code>
• Результат: <tg-emoji emoji-id="5458425656759032455">🙀</tg-emoji>
• Описание: Telegram Premium emoji, требуют ID с Fragment.
""".strip()


def menu_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📨 Отправить рассылку", callback_data="broadcast_start"
                ),
                InlineKeyboardButton(
                    text="ℹ️ Инфо по тегам", callback_data="broadcast_info_menu"
                ),
            ]
        ]
    )


def back_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="broadcast_back")]
        ]
    )


def confirm_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Отправить", callback_data="broadcast_send"
                ),
                InlineKeyboardButton(
                    text="✏️ Редактировать", callback_data="broadcast_start"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="ℹ️ Инфо по тегам", callback_data="broadcast_info_confirm"
                ),
                InlineKeyboardButton(
                    text="❌ Отменить", callback_data="broadcast_cancel"
                ),
            ],
        ]
    )


@router.message(Command("broadcast"))
async def broadcast_entry(message: Message, state: FSMContext):
    admins = await get_admins()
    if message.from_user.id not in admins:
        return await message.answer("⛔️ У вас нет доступа")
    await message.answer("📢 Выберите действие:", reply_markup=menu_kb())
    await state.set_state(BroadcastState.menu)


@router.callback_query(F.data == "broadcast_start")
async def start_broadcast_input(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "✏️ Введите текст рассылки в ответ на это сообщение:"
    )
    await state.set_state(BroadcastState.waiting_text)


@router.message(BroadcastState.waiting_text)
async def get_broadcast_text(message: Message, state: FSMContext):
    await state.update_data(text=message.text)
    await message.answer(
        f"<b>👁 Предпросмотр:</b>\n\n{message.text}",
        parse_mode=ParseMode.HTML,
        reply_markup=confirm_kb(),
    )
    await state.set_state(BroadcastState.confirm)


@router.callback_query(F.data == "broadcast_info_menu")
async def show_info_from_menu(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        info_text.format(
            user_id=callback.from_user.id, username=callback.from_user.username
        ),
        parse_mode=ParseMode.HTML,
        reply_markup=back_kb(),
    )
    await state.set_state(BroadcastState.info_back_to_menu)


@router.callback_query(F.data == "broadcast_info_confirm")
async def show_info_from_confirm(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        info_text.format(
            user_id=callback.from_user.id, username=callback.from_user.username
        ),
        parse_mode=ParseMode.HTML,
        reply_markup=back_kb(),
    )
    await state.set_state(BroadcastState.info_back_to_confirm)


@router.callback_query(F.data == "broadcast_back")
async def back(callback: CallbackQuery, state: FSMContext):
    current_state = await state.get_state()
    data = await state.get_data()
    if current_state == BroadcastState.info_back_to_confirm.state:
        text = data.get("text", "")
        await callback.message.edit_text(
            f"<b>👁 Предпросмотр:</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            reply_markup=confirm_kb(),
        )
        await state.set_state(BroadcastState.confirm)
    else:
        await callback.message.edit_text(
            "📢 Выберите действие:", reply_markup=menu_kb()
        )
        await state.set_state(BroadcastState.menu)


@router.callback_query(F.data == "broadcast_cancel")
async def cancel_broadcast(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Рассылка отменена.", reply_markup=menu_kb())


@router.callback_query(F.data == "broadcast_send")
async def send_broadcast(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    text = data.get("text", "")
    users = await get_users()

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📢 Новостной канал", url="https://t.me/your_news_channel"
                ),
                InlineKeyboardButton(
                    text="🏠 Главное меню", callback_data="welcome_start"
                ),
            ]
        ]
    )

    success = 0
    failed = 0

    for user_id in users:
        try:
            await callback.bot.send_message(
                chat_id=user_id,
                text=text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML,
            )
            success += 1
        except:
            failed += 1

    await state.clear()
    await callback.message.edit_text(
        f"✅ Рассылка завершена\n\n<b>Успешно:</b> {success}\n<b>Не доставлено:</b> {failed}",
        parse_mode=ParseMode.HTML,
    )


@router.callback_query(F.data == "withdraw_settings")
async def withdraw_settings_callback(callback: CallbackQuery):
    admins = await get_admins()
    user_id = callback.from_user.id
    if user_id not in admins:
        await callback.answer("У вас нет доступа")
        return

    chats = await get_all_chats_vers()

    if not chats:
        text = "📭 Сейчас в базе нет добавленных чатов."
        buttons = []
    else:
        text = "📚 Список привязанных чатов:"
        buttons = [
            [InlineKeyboardButton(text=chat["url"], callback_data=f"vers_{chat['id']}")]
            for chat in chats
        ]

    buttons.append(
        [
            InlineKeyboardButton(text="➕ Добавить", callback_data="add_vers"),
            InlineKeyboardButton(text="🗑 Удалить все", callback_data="remove_all_vers"),
        ]
    )
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")])

    await callback.message.edit_text(
        text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("vers_"))
async def selected_chat_callback_1(callback: CallbackQuery):
    chat_id = int(callback.data.split("_")[1])

    buttons = [
        [
            InlineKeyboardButton(
                text="🗑 Удалить", callback_data=f"delete_vers_{chat_id}"
            )
        ],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="withdraw_settings")],
    ]

    await callback.message.edit_text(
        f"Выбран чат с ID: `{chat_id}`",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("delete_vers_"))
async def delete_chat_callback_1(callback: CallbackQuery):
    chat_id = int(callback.data.split("_")[2])
    await remove_chat_by_id(chat_id)

    await callback.answer("✅ Чат удалён")
    await withdraw_settings_callback(callback)


@router.callback_query(F.data == "remove_all_vers")
async def remove_all_chats_callback_1(callback: CallbackQuery):
    await remove_all_chats_vers()
    await callback.answer("✅ Все чаты удалены")
    await withdraw_settings_callback(callback)


class AddVers(StatesGroup):
    waiting_for_url = State()


@router.callback_query(F.data == "add_vers")
async def add_chat_callback_1(callback: CallbackQuery, state: FSMContext):
    admins = await get_admins()
    if callback.from_user.id not in admins:
        await callback.answer("⛔️ У вас нет доступа")
        return

    await callback.message.edit_text(
        "🔗 Отправьте ссылку на чат/топик, например:\n"
        "`https://t.me/somechannel/123` или `t.me/c/123456789/55`",
        parse_mode="Markdown",
    )
    await state.set_state(AddVers.waiting_for_url)


@router.message(AddVers.waiting_for_url)
async def process_chat_url_2(message: Message, state: FSMContext):
    url = message.text.strip()

    pattern = re.compile(
        r"^(https?:\/\/)?(t\.me\/c\/\d+\/\d+|t\.me\/[a-zA-Z0-9_]+\/?\d*)$"
    )

    if not pattern.match(url):
        await message.answer(
            "❌ Неверный формат ссылки. Пример: `https://t.me/c/123456789/1`",
            parse_mode="Markdown",
        )
        return

    url = re.sub(r"^https?:\/\/", "", url)

    await add_chat_vers(url)
    await message.answer("✅ Чат добавлен в базу.")
    await state.clear()
