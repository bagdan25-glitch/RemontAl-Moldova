import os
import logging

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

TEXT = {
    "ru": {
        "welcome": "Здравствуйте! 👋 Это RemontAl — помощь с ремонтом в Молдове.\nВыберите действие:",
        "services": "Наши услуги:\n• Покраска стен и потолков\n• Шпаклёвка\n• Штукатурка\n• Поклейка обоев",
        "order": "Опишите, пожалуйста, какие работы вам нужны и в каком населённом пункте Молдовы. Одним сообщением.",
        "price": "Для предварительной оценки напишите вид работ, площадь в м² и населённый пункт. Точную цену можно определить после уточнения деталей.",
        "contact": "Напишите свой номер телефона или удобный способ связи.",
        "thanks": "Спасибо! Ваша заявка получена.",
    },
    "ro": {
        "welcome": "Bună ziua! 👋 Acesta este RemontAl — servicii de reparații în Moldova.\nAlegeți o opțiune:",
        "services": "Servicii:\n• Vopsirea pereților și tavanelor\n• Chituire\n• Tencuire\n• Aplicarea tapetului",
        "order": "Descrieți lucrările necesare și localitatea din Moldova. Trimiteți detaliile într-un singur mesaj.",
        "price": "Pentru o estimare, indicați tipul lucrărilor, suprafața în m² și localitatea. Prețul exact se stabilește după clarificarea detaliilor.",
        "contact": "Scrieți numărul de telefon sau metoda preferată de contact.",
        "thanks": "Mulțumim! Cererea dumneavoastră a fost primită.",
    },
}

MENUS = {
    "ru": [
        ["🇷🇺 Русский", "🇷🇴 Română"],
        ["🛠 Услуги", "💰 Расчёт цены"],
        ["📝 Заказать", "☎️ Контакты"],
    ],
    "ro": [
        ["🇷🇺 Русский", "🇷🇴 Română"],
        ["🛠 Servicii", "💰 Calcul preț"],
        ["📝 Comandă", "☎️ Contact"],
    ],
}

BUTTONS = {
    "ru": {
        "🛠 Услуги": "services",
        "💰 Расчёт цены": "price",
        "📝 Заказать": "order",
        "☎️ Контакты": "contact",
    },
    "ro": {
        "🛠 Servicii": "services",
        "💰 Calcul preț": "price",
        "📝 Comandă": "order",
        "☎️ Contact": "contact",
    },
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["lang"] = "ru"
    await update.message.reply_text(
        TEXT["ru"]["welcome"],
        reply_markup=ReplyKeyboardMarkup(MENUS["ru"], resize_keyboard=True),
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None:
        return

    value = message.text or ""
    if value == "🇷🇺 Русский":
        context.user_data["lang"] = "ru"
        lang = "ru"
        await message.reply_text(
            TEXT[lang]["welcome"],
            reply_markup=ReplyKeyboardMarkup(MENUS[lang], resize_keyboard=True),
        )
        return

    if value == "🇷🇴 Română":
        context.user_data["lang"] = "ro"
        lang = "ro"
        await message.reply_text(
            TEXT[lang]["welcome"],
            reply_markup=ReplyKeyboardMarkup(MENUS[lang], resize_keyboard=True),
        )
        return

    lang = context.user_data.get("lang", "ru")
    action = BUTTONS[lang].get(value)

    if action in ("services", "price", "order", "contact"):
        context.user_data["waiting_for"] = action if action in ("order", "contact") else None
        await message.reply_text(TEXT[lang][action])
        return

    waiting_for = context.user_data.pop("waiting_for", None)
    if waiting_for:
        if ADMIN_ID:
            try:
                await context.bot.send_message(
                    chat_id=int(ADMIN_ID),
                    text=(
                        "Новая заявка RemontAl\n"
                        f"От: {message.from_user.full_name}\n"
                        f"Telegram ID: {message.from_user.id}\n"
                        f"Тип: {waiting_for}\n"
                        f"Сообщение: {value or '[без текста]'}"
                    ),
                )
                if message.photo:
                    await context.bot.send_photo(
                        chat_id=int(ADMIN_ID),
                        photo=message.photo[-1].file_id,
                    )
            except (ValueError, Exception):
                logging.exception("Не удалось отправить заявку администратору")

        await message.reply_text(TEXT[lang]["thanks"])
        return

    await message.reply_text(
        TEXT[lang]["welcome"],
        reply_markup=ReplyKeyboardMarkup(MENUS[lang], resize_keyboard=True),
    )


async def main() -> None:
    if not TOKEN:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Добавьте токен в переменные окружения хостинга."
        )

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))
    logging.info("RemontAl bot started")
    await app.run_polling()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
