import datetime
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ==========================================
# SETTINGS
# ==========================================
TOKEN = "8488544957:AAEZyDKX1wsZboDJxBZ5BZC2wnnw44QdpGw"

REPORT_CHAT_ID = -1003910417463
REPORT_TOPIC_ID = 2

RATE_PER_HOUR = 4.0
PNH = pytz.timezone("Asia/Phnom_Penh")

ITEMS = {
    "water": 0.25,
    "coca": 0.75,
    "sting": 0.75,
}

# ==========================================
# MEMORY
# ==========================================
tables = {
    1: {"start": None, "counts": {i: 0 for i in ITEMS}},
    2: {"start": None, "counts": {i: 0 for i in ITEMS}},
}

daily_income = 0.0
last_report_date = None

# ==========================================
# MENU
# ==========================================
def menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔵 Table 1", callback_data="t_1"),
            InlineKeyboardButton("🟣 Table 2", callback_data="t_2"),
        ],
        [
            InlineKeyboardButton("▶️ Start", callback_data="go"),
            InlineKeyboardButton("⛔ End", callback_data="stop"),
        ],
        [
            InlineKeyboardButton("💧 Water +", callback_data="add_water"),
            InlineKeyboardButton("🥤 Coca +", callback_data="add_coca"),
            InlineKeyboardButton("🥤 Sting +", callback_data="add_sting"),
        ],
        [
            InlineKeyboardButton("💧 Water -", callback_data="rem_water"),
            InlineKeyboardButton("🥤 Coca -", callback_data="rem_coca"),
            InlineKeyboardButton("🥤 Sting -", callback_data="rem_sting"),
        ],
    ])

# ==========================================
# STATUS
# ==========================================
def status(t):
    data = tables[t]

    if data["start"]:
        state = "🟢 RUNNING"
        start_time = data["start"].strftime("%H:%M:%S")
    else:
        state = "IDLE"
        start_time = "-"

    items = [
        f"{k.capitalize()} x{v}"
        for k, v in data["counts"].items()
        if v > 0
    ]

    item_text = "\n".join(items) if items else "None"

    return (
        "🎱 Billard POS Ready\n"
        f"📍 Current: Table {t} ({state})\n"
        f"⏰ Start: {start_time}\n"
        "🛒 Item:\n"
        f"{item_text}\n"
        "----------"
    )

# ==========================================
# START
# ==========================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["t"] = 1
    await update.message.reply_text(
        status(1),
        reply_markup=menu()
    )

# ==========================================
# REPORT
# ==========================================
async def testreport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global daily_income

    today = datetime.datetime.now(PNH).strftime("%Y-%m-%d")

    try:
        await context.bot.send_message(
            chat_id=REPORT_CHAT_ID,
            message_thread_id=REPORT_TOPIC_ID,
            text=(
                "THE SDK BILLARD STUDIO BOT\n"
                "DAILY REPORT\n"
                f"Date: {today}\n"
                "----------\n"
                f"Income: ${daily_income:.2f}"
            )
        )

        await update.message.reply_text("✅ Report sent")

    except Exception as e:
        await update.message.reply_text(f"❌ Report failed:\n{e}")

# ==========================================
# AUTO REPORT 10:30 PM
# ==========================================
async def auto_report(context: ContextTypes.DEFAULT_TYPE):
    global daily_income, last_report_date

    now = datetime.datetime.now(PNH)

    if now.hour == 22 and now.minute == 30:
        today = now.date()

        if last_report_date == today:
            return

        try:
            await context.bot.send_message(
                chat_id=REPORT_CHAT_ID,
                message_thread_id=REPORT_TOPIC_ID,
                text=(
                    "THE SDK BILLARD STUDIO BOT\n"
                    "DAILY REPORT\n"
                    "----------\n"
                    f"Date: {today.strftime('%Y-%m-%d')}\n"
                    f"Income: ${daily_income:.2f}"
                )
            )

            daily_income = 0.0
            last_report_date = today

        except Exception as e:
            print(f"Auto report failed: {e}")

# ==========================================
# CALLBACKS
# ==========================================
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global daily_income

    q = update.callback_query
    await q.answer()

    t = context.user_data.get("t", 1)
    now = datetime.datetime.now(PNH)

    if q.data.startswith("t_"):
        t = int(q.data.split("_")[1])
        context.user_data["t"] = t

    elif q.data == "go":
        if not tables[t]["start"]:
            tables[t]["start"] = now

    elif q.data == "stop":
        start = tables[t]["start"]

        if start:
            secs = (now - start).total_seconds()

            play = (secs / 3600) * RATE_PER_HOUR
            drink = sum(
                v * ITEMS[k]
                for k, v in tables[t]["counts"].items()
            )
            total = play + drink

            daily_income += total

            h = int(secs // 3600)
            m = int((secs % 3600) // 60)

            drinks = [
                f"{k.capitalize()} x{v} = ${v * ITEMS[k]:.2f}"
                for k, v in tables[t]["counts"].items()
                if v > 0
            ]

            drink_text = "\n".join(drinks) if drinks else "None"

            bill = (
                f"🎱 Table {t} RECEIPT\n"
                f"Start: {start.strftime('%H:%M:%S')}\n"
                f"End: {now.strftime('%H:%M:%S')}\n"
                f"TOTAL HOUR: {h}h {m}m\n"
                "----------\n"
                "🍹 Drinks:\n"
                f"{drink_text}\n"
                "----------\n"
                f"TOTAL: ${total:.2f}"
            )

            await q.message.reply_text(bill)

            tables[t] = {
                "start": None,
                "counts": {i: 0 for i in ITEMS}
            }

    elif q.data.startswith("add_"):
        item = q.data.replace("add_", "")
        tables[t]["counts"][item] += 1

    elif q.data.startswith("rem_"):
        item = q.data.replace("rem_", "")
        if tables[t]["counts"][item] > 0:
            tables[t]["counts"][item] -= 1

    await q.message.edit_text(
        status(t),
        reply_markup=menu()
    )

# ==========================================
# RUN
# ==========================================
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("testreport", testreport))
    app.add_handler(CallbackQueryHandler(handle))

    app.job_queue.run_repeating(
        auto_report,
        interval=60,
        first=5
    )

    app.run_polling()