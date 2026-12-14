import os
from anthropic import AsyncAnthropic
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
OWNER_ID = os.environ.get("OWNER_ID")
MODEL = os.environ.get("MODEL", "claude-opus-5-5")

client = AsyncAnthropic()
history = []

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_user.id) == OWNER_ID:
        history.clear()
        await update.message.reply_text("已清空记录")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if not OWNER_ID:
        await update.message.reply_text(f"你的ID是 {user_id}，把它填到Railway的 OWNER_ID 里")
        return
    if user_id != OWNER_ID:
        return

    history.append({"role": "user", "content": update.message.text})
    del history[:-40]

    try:
        response = await client.messages.create(
            model=MODEL,
            max_tokens=2048,
            messages=history,
        )
        reply = "".join(b.text for b in response.content if b.type == "text")
    except Exception as e:
        history.pop()
        await update.message.reply_text(f"出错了：{e}")
        return

    if not reply:
        reply = "……"
    history.append({"role": "assistant", "content": reply})
    for i in range(0, len(reply), 4000):
        await update.message.reply_text(reply[i:i + 4000])

app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
app.add_handler(CommandHandler("reset", reset))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
app.run_polling()
