from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

from config import BOT_TOKEN
from database import init_db, register_user
from handlers import handle_message
from admin import (
    handle_admin_reply,
    moderate_group_message,
    ban_command,
    unban_command,
    users_command,
    who_command,
    admin_menu,
    start_new_message,
    show_recent_messages,
    select_reply_target,
    admin_back,
    handle_admin_private_message,
    handle_callback_query,
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user:
        register_user(user.id, user.username, user.first_name, user.last_name)
    await update.message.reply_text(
        "مرحبًا بك في الإصدار الجديد من بوت اتحاد طلبة طب الأسنان 🦷\n"
        "يمكنك الآن إرسال رسالة جديدة أو الرد على آخر الرسائل الموجودة في المجموعة\n"
        "اضغط /menu"
    )


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await admin_menu(update, context)


def main():
    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CommandHandler("who", who_command))

    app.add_handler(
        MessageHandler(
            filters.ALL & filters.ChatType.GROUPS,
            moderate_group_message,
        ),
        group=0,
    )

    app.add_handler(
        MessageHandler(
            filters.REPLY & ~filters.ChatType.PRIVATE,
            handle_admin_reply,
        ),
        group=1,
    )

    # جميع أزرار القائمة تمر عبر Handler واحد
    # حتى نضمن التقاط أي Callback Query بشكل موثوق.
    app.add_handler(
        CallbackQueryHandler(
            handle_callback_query
        ),
        group=2,
    )

    app.add_handler(
        MessageHandler(
            ~filters.COMMAND & filters.ChatType.PRIVATE,
            handle_admin_private_message,
        ),
        group=3,
    )

    app.add_handler(
        MessageHandler(
            ~filters.COMMAND & filters.ChatType.PRIVATE,
            handle_message,
        ),
        group=4,
    )

    print("✅ Bot is running...")
    app.run_polling(
        drop_pending_updates=True,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
