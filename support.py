import asyncio
import logging
import os
from typing import Literal, Optional

from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from dotenv import load_dotenv


# Load environment
load_dotenv()
BOT_TOKEN = os.getenv("8305603845:AAE5hEHDbuhjWHTF3wj_m6y7xR2DK11FelU", "").strip()
ADMIN_CHAT_ID_RAW = os.getenv("4916379829", "").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Put it in .env")

try:
    ADMIN_CHAT_ID: Optional[int] = int(ADMIN_CHAT_ID_RAW) if ADMIN_CHAT_ID_RAW else None
except ValueError:
    raise RuntimeError("ADMIN_CHAT_ID must be an integer (e.g., -1001234567890)")

if ADMIN_CHAT_ID is None:
    raise RuntimeError("ADMIN_CHAT_ID is not set. Put it in .env")

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


# States
class Form(StatesGroup):
    choosing_language = State()
    waiting_message = State()


Lang = Literal["ru", "en"]


# UI: language keyboard
lang_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
            InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
        ]
    ]
)


# Texts
TEXTS = {
    "ru": {
        "start": (
            "👋 Добро пожаловать!\n\n"
            "Пожалуйста, выберите язык обслуживания."
        ),
        "ask": (
            "✉️ Пожалуйста, отправьте ваше сообщение: жалобу, замечание или предложение.\n\n"
            "🛟 Наши администраторы внимательно рассмотрят его и свяжутся с вами при необходимости."
        ),
        "ack": (
            "✅ Спасибо! Ваше сообщение передано нашим администраторам.\n"
            "⏳ Пожалуйста, ожидайте ответ."
        ),
        "error": (
            "⚠️ Произошла ошибка при обработке сообщения. Попробуйте ещё раз позже."
        ),
        "header_for_admin": "📩 Новое сообщение от клиента (язык: RU)",
        "cancel": "❌ Действие отменено. Нажмите /start, чтобы начать заново.",
    },
    "en": {
        "start": (
            "👋 Welcome!\n\n"
            "Please choose your service language."
        ),
        "ask": (
            "✉️ Please send your message: a complaint, remark, or suggestion.\n\n"
            "🛟 Our administrators will carefully review it and contact you if needed."
        ),
        "ack": (
            "✅ Thank you! Your message has been forwarded to our administrators.\n"
            "⏳ Please wait for a reply."
        ),
        "error": (
            "⚠️ An error occurred while processing your message. Please try again later."
        ),
        "header_for_admin": "📩 New client message (language: EN)",
        "cancel": "❌ Action cancelled. Press /start to begin again.",
    },
}


def get_user_ref(u: types.User) -> str:
    if u.username:
        return f"@{u.username}"
    name = f"{u.first_name or ''} {u.last_name or ''}".strip()
    return name or str(u.id)


async def on_start(message: types.Message, state: FSMContext):
    await state.clear()
    # Try to detect existing language, else show keyboard
    await message.answer(
        TEXTS["ru"]["start"] + "\n\n" + TEXTS["en"]["start"],
        reply_markup=lang_kb,
    )
    await state.set_state(Form.choosing_language)


async def on_choose_lang(callback: types.CallbackQuery, state: FSMContext):
    lang: Lang = "ru" if callback.data == "lang_ru" else "en"
    await state.update_data(lang=lang)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("OK")
    await callback.message.answer(TEXTS[lang]["ask"]) 
    await state.set_state(Form.waiting_message)


async def on_cancel(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang: Lang = data.get("lang", "ru")
    await state.clear()
    await message.answer(TEXTS[lang]["cancel"])


async def on_user_message(message: types.Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    lang: Lang = data.get("lang", "ru")

    # Inform admins: header with brief user info
    try:
        header = (
            f"{TEXTS[lang]['header_for_admin']}\n"
            f"👤 Пользователь: {get_user_ref(message.from_user)} (ID: {message.from_user.id})\n"
            f"🆔 Chat ID: {message.chat.id}"
            if lang == "ru"
            else
            f"{TEXTS[lang]['header_for_admin']}\n"
            f"👤 User: {get_user_ref(message.from_user)} (ID: {message.from_user.id})\n"
            f"🆔 Chat ID: {message.chat.id}"
        )
        await bot.send_message(chat_id=ADMIN_CHAT_ID, text=header)

        # Copy the original message (works for all content types)
        await bot.copy_message(
            chat_id=ADMIN_CHAT_ID,
            from_chat_id=message.chat.id,
            message_id=message.message_id,
        )

        await message.answer(TEXTS[lang]["ack"], parse_mode=ParseMode.HTML)
        await state.clear()  # Finish the flow
    except Exception as e:
        logger.exception("Failed to forward message: %s", e)
        await message.answer(TEXTS[lang]["error"]) 


async def main() -> None:
    bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
    dp = Dispatcher(storage=MemoryStorage())

    # Routers/Handlers
    dp.message.register(on_start, CommandStart())
    dp.callback_query.register(on_choose_lang, F.data.in_({"lang_ru", "lang_en"}))
    dp.message.register(on_cancel, F.text.in_({"/cancel", "cancel", "Отмена", "отмена"}))
    dp.message.register(on_user_message, Form.waiting_message)

    logger.info("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")

