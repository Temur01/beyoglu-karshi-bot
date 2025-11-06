from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

# ====== O'ZGARTIRISH KERAK ======
TOKEN = "8197814720:AAGNdxaiahCeRBy_PIDoCpP-LiMp6pNFPAo"
TAKLIF_KANAL_ID = -1003186176690
SHIKOYAT_KANAL_ID = -1003186176690
# ================================

# --- Tillar bo‘yicha matnlar ---
TEXTS = {
    "uz": {
        "start": "Tilni tanlang:",
        "ask_name": "Salom! 😊 Iltimos, ismingizni kiriting:",
        "ask_phone": "Endi telefon raqamingizni yuboring:",
        "choose": "Rahmat! Endi quyidagilardan birini tanlang:",
        "suggestion": "Taklifingizni yozing:",
        "complaint": "Shikoyatingizni yozing:",
        "confirm": "Rostan ham shu xabarni yubormoqchisiz yoki o‘zgartirish kiritasiz?",
        "sent": "✅ Xabaringiz qabul qilindi, rahmat!",
        "btn_suggestion": "📩 Taklif yuborish",
        "btn_complaint": "😡 Shikoyat yozish",
        "btn_send": "✅ Yuborish",
        "btn_edit": "✏️ O‘zgartirish"
    },
    "ru": {
        "start": "Выберите язык:",
        "ask_name": "Здравствуйте! 😊 Пожалуйста, введите ваше имя:",
        "ask_phone": "Теперь отправьте свой номер телефона:",
        "choose": "Спасибо! Теперь выберите одно из следующих:",
        "suggestion": "Напишите своё предложение:",
        "complaint": "Напишите свою жалобу:",
        "confirm": "Вы действительно хотите отправить это сообщение или изменить его?",
        "sent": "✅ Ваше сообщение принято, спасибо!",
        "btn_suggestion": "📩 Отправить предложение",
        "btn_complaint": "😡 Оставить жалобу",
        "btn_send": "✅ Отправить",
        "btn_edit": "✏️ Изменить"
    },
    "en": {
        "start": "Choose your language:",
        "ask_name": "Hello! 😊 Please enter your name:",
        "ask_phone": "Now please send your phone number:",
        "choose": "Thanks! Now choose one option below:",
        "suggestion": "Please write your suggestion:",
        "complaint": "Please write your complaint:",
        "confirm": "Are you sure you want to send this message or edit it?",
        "sent": "✅ Your message has been received, thank you!",
        "btn_suggestion": "📩 Send suggestion",
        "btn_complaint": "😡 Submit complaint",
        "btn_send": "✅ Send",
        "btn_edit": "✏️ Edit"
    }
}

# --- Til tanlash ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🇺🇿 O‘zbek tili", callback_data="lang_uz")],
        [InlineKeyboardButton("🇷🇺 Русский язык", callback_data="lang_ru")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")]
    ]
    await update.message.reply_text("Tilni tanlang / Choose language / Выберите язык:", reply_markup=InlineKeyboardMarkup(keyboard))

# --- Tasdiqlash tugmalari ---
def confirm_buttons(lang):
    keyboard = [
        [InlineKeyboardButton(TEXTS[lang]["btn_send"], callback_data='send')],
        [InlineKeyboardButton(TEXTS[lang]["btn_edit"], callback_data='edit')]
    ]
    return InlineKeyboardMarkup(keyboard)

# --- Foydalanuvchi matnlarini qabul qilish ---
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    lang = context.user_data.get("lang", "uz")
    step = context.user_data.get("step")

    # 1. ism
    if step == "ism":
        context.user_data["ism"] = user_text
        context.user_data["step"] = "telefon"

        keyboard = ReplyKeyboardMarkup(
            [[KeyboardButton("📞 Telefon raqamni yuborish", request_contact=True)]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
        await update.message.reply_text(TEXTS[lang]["ask_phone"], reply_markup=keyboard)

    # 2. telefon
    elif step == "telefon":
        context.user_data["telefon"] = user_text
        context.user_data["step"] = "tanlov"

        lang = context.user_data.get("lang", "uz")
        keyboard = [
            [InlineKeyboardButton(TEXTS[lang]["btn_suggestion"], callback_data="taklif")],
            [InlineKeyboardButton(TEXTS[lang]["btn_complaint"], callback_data="shikoyat")]
        ]
        await update.message.reply_text(TEXTS[lang]["choose"], reply_markup=InlineKeyboardMarkup(keyboard))

    # 3. taklif yoki shikoyat yozish
    elif step in ["taklif_matni", "shikoyat_matni"]:
        context.user_data["matn"] = user_text
        await update.message.reply_text(TEXTS[lang]["confirm"], reply_markup=confirm_buttons(lang))
        context.user_data["step"] = "tasdiqlash"

# --- Kontakt yuborilsa ---
async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "uz")
    contact = update.message.contact
    context.user_data["telefon"] = contact.phone_number
    context.user_data["step"] = "tanlov"

    keyboard = [
        [InlineKeyboardButton(TEXTS[lang]["btn_suggestion"], callback_data="taklif")],
        [InlineKeyboardButton(TEXTS[lang]["btn_complaint"], callback_data="shikoyat")]
    ]
    await update.message.reply_text(TEXTS[lang]["choose"], reply_markup=InlineKeyboardMarkup(keyboard))

# --- Tugmalarni boshqarish ---
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    # --- Til tanlansa ---
    if data.startswith("lang_"):
        lang = data.split("_")[1]
        context.user_data["lang"] = lang
        context.user_data["step"] = "ism"
        await query.message.reply_text(TEXTS[lang]["ask_name"])
        return

    lang = context.user_data.get("lang", "uz")
    step = context.user_data.get("step")

    # --- Taklif / Shikoyat tanlansa ---
    if step == "tanlov":
        if data == "taklif":
            context.user_data["step"] = "taklif_matni"
            context.user_data["prev_step"] = "taklif_matni"
            await query.message.reply_text(TEXTS[lang]["suggestion"])
        elif data == "shikoyat":
            context.user_data["step"] = "shikoyat_matni"
            context.user_data["prev_step"] = "shikoyat_matni"
            await query.message.reply_text(TEXTS[lang]["complaint"])

    # --- Yuborish / O‘zgartirish ---
    elif step == "tasdiqlash":
        if data == "send":
            ism = context.user_data.get("ism", "Noma’lum")
            telefon = context.user_data.get("telefon", "Noma’lum")
            username = f"@{query.from_user.username}" if query.from_user.username else f"id:{query.from_user.id}"
            matn = context.user_data.get("matn", "")
            prev_type = context.user_data.get("prev_step", "taklif_matni")
            type_ = "taklif" if prev_type == "taklif_matni" else "shikoyat"

            chat_id = TAKLIF_KANAL_ID if type_ == "taklif" else SHIKOYAT_KANAL_ID
            title = "📩 Taklif" if type_ == "taklif" else "😡 Shikoyat"

            await context.bot.send_message(
                chat_id=chat_id,
                text=f"{title}:\n👤 Ism: {ism}\n📞 Tel: {telefon}\n🔗 {username}\n✏️ Matn:\n{matn}"
            )
            await query.message.reply_text(TEXTS[lang]["sent"])
            context.user_data.clear()

        elif data == "edit":
            prev_step = context.user_data.get("prev_step", "taklif_matni")
            context.user_data["step"] = prev_step
            await query.message.reply_text(TEXTS[lang]["suggestion" if prev_step == "taklif_matni" else "complaint"])

# --- Simple HTTP server for Render.com port binding ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'Bot is running')
    
    def log_message(self, format, *args):
        pass  # Suppress logging

def run_server():
    port = int(os.environ.get('PORT', 10000))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    print(f"✅ HTTP server listening on port {port}")
    server.serve_forever()

# --- Botni ishga tushirish ---
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.CONTACT, handle_contact))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

# Start HTTP server in a separate thread
server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()

print("✅ Bot ishga tushdi...")
app.run_polling()
