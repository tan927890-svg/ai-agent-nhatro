import asyncio
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes
from telegram import Update

async def handle(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    print(f"Chat ID của bạn: {update.effective_chat.id}")

app = ApplicationBuilder().token("YOUR_BOT_TOKEN").build()
app.add_handler(MessageHandler(filters.TEXT, handle))
app.run_polling()