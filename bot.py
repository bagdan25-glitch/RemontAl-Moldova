
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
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
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is not configured")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TEXT = {
    "ru": {
        "welcome": "Здравствуйте! 👋 Это RemontAl — помощь с ремонтом в Молдове.\nВыберите действие:",
        "services": "Наши услуги:\n• Покраска стен и потолков\n• Шпаклёвка\n• Штукатурка\n• Поклейка обоев",
        "order": "Опишите, какие работы вам нужны и в каком населённом пункте Молдовы. Можно также отправить фотографии.",
        "price": "Для предварительной оценки напишите вид работ, площадь в м² и населённый пункт.",
        "contact": "Напишите свой номер телефона или удобный способ связи.",
        "thanks": "Спасибо! Ваша заявка получена. Мы свяжемся с вами.",
    },
    "ro": {
        "welcome": "Bună ziua! 👋 Acesta este RemontAl — servicii de reparații în Moldova.\nAlegeți o opțiune:",
        "services": "Servicii:\n• Vopsirea pereților și tavanelor\n• Chituire\n• Tencuire\n• Aplicarea tapetului",
        "order": "Descrieți lucrările necesare și localitatea. Puteți trimite și fotografii.",
        "price": "Pentru o estimare, indicați tipul lucrărilor, suprafața în m² și localitatea.",
        "contact": "Scrieți numărul de telefon sau metoda preferată de contact.",
        "thanks": "Mulțumim! Cererea dumneavoastră a fost primită. Vă vom contacta.",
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


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["lang"] = "ru"
    await update.message.reply_text(
        TEXT["ru"]["welcome"],
        reply_markup=ReplyKeyboardMarkup(
            MENUS["ru"], resize_keyboard=True
        ),
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if message is None:
        return

    value = message.text or ""

    if value == "🇷🇺 Русский":
        lang = "ru"
        context.user_data["lang"] = lang
        await message.reply_text(
            TEXT[lang]["welcome"],
            reply_markup=ReplyKeyboardMarkup(
                MENUS[lang], resize_keyboard=True
            ),
        )
        return

    if value == "🇷🇴 Română":
        lang = "ro"
        context.user_data["lang"] = lang
        await message.reply_text(
            TEXT[lang]["welcome"],
            reply_markup=ReplyKeyboardMarkup(
                MENUS[lang], resize_keyboard=True
            ),
        )
        return

    lang = context.user_data.get("lang", "ru")
    action = BUTTONS[lang].get(value)

    if action:
        if action in ("order", "contact", "price"):
            context.user_data["waiting_for"] = action
        else:
            context.user_data.pop("waiting_for", None)

        await message.reply_text(TEXT[lang][action])
        return

    waiting_for = context.user_data.get("waiting_for")

    if waiting_for:
        if ADMIN_ID:
            try:
                admin_id = int(ADMIN_ID)
                user = message.from_user

                await context.bot.send_message(
                    chat_id=admin_id,
                    text=(
                        "📩 Новая заявка RemontAl\n"
                        f"Имя: {user.full_name}\n"
                        f"Telegram ID: {user.id}\n"
                        f"Тип: {waiting_for}\n"
                        f"Сообщение: {value or '[фотография]'}"
                    ),
                )

                if message.photo:
                    await context.bot.send_photo(
                        chat_id=admin_id,
                        photo=message.photo[-1].file_id,
                    )

                elif message.document:
                    await context.bot.send_document(
                        chat_id=admin_id,
                        document=message.document.file_id,
                    )

            except Exception:
                logger.exception("Не удалось передать заявку администратору")

        context.user_data.pop("waiting_for", None)
        await message.reply_text(TEXT[lang]["thanks"])
        return

    await message.reply_text(
        TEXT[lang]["welcome"],
        reply_markup=ReplyKeyboardMarkup(
            MENUS[lang], resize_keyboard=True
        ),
    )


telegram_app = Application.builder().token(TOKEN).build()
telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(
    MessageHandler(filters.ALL & ~filters.COMMAND, handle_message)
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await telegram_app.initialize()
    await telegram_app.start()

    render_url = os.getenv("RENDER_EXTERNAL_URL")
    if not render_url:
        raise RuntimeError("RENDER_EXTERNAL_URL is not configured")

    await telegram_app.bot.set_webhook(
        url=f"{render_url}/telegram",
        secret_token=WEBHOOK_SECRET or None,
    )

    logger.info("RemontAl webhook started")

    yield

    await telegram_app.bot.delete_webhook()
    await telegram_app.stop()
    await telegram_app.shutdown()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def home():
    return {"status": "RemontAl bot is running"}


@app.post("/telegram")
async def telegram_webhook(request: Request):
    if WEBHOOK_SECRET:
        received_secret = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token"
        )
        if received_secret != WEBHOOK_SECRET:
            raise HTTPException(status_code=403, detail="Forbidden")

    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)

    return {"ok": True}
