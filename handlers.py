from telegram import Update
from telegram.ext import ContextTypes

from config import GROUP_ID
from database import save_message, save_group_message, is_banned
from antispam import can_send


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message:
        return

    user_id = update.effective_user.id

    if is_banned(user_id):
        await message.reply_text("🚫 تم حظرك من استخدام البوت.")
        return

    allowed, remaining = can_send(user_id)
    if not allowed:
        await message.reply_text(
            f"⏳ الرجاء الانتظار {remaining} ثانية قبل إرسال رسالة جديدة."
        )
        return

    sent = None

    if message.text:
        sent = await context.bot.send_message(
            chat_id=GROUP_ID,
            text=f"📩 رسالة مجهولة:\n\n{message.text}",
        )
        message_type = "text"
        file_id = None
        text = message.text
        caption = None

    elif message.photo:
        sent = await context.bot.send_photo(
            chat_id=GROUP_ID,
            photo=message.photo[-1].file_id,
            caption=message.caption,
        )
        message_type = "photo"
        file_id = message.photo[-1].file_id
        text = None
        caption = message.caption

    elif message.video:
        sent = await context.bot.send_video(
            chat_id=GROUP_ID,
            video=message.video.file_id,
            caption=message.caption,
        )
        message_type = "video"
        file_id = message.video.file_id
        text = None
        caption = message.caption

    elif message.document:
        sent = await context.bot.send_document(
            chat_id=GROUP_ID,
            document=message.document.file_id,
            caption=message.caption,
        )
        message_type = "document"
        file_id = message.document.file_id
        text = None
        caption = message.caption

    elif message.voice:
        sent = await context.bot.send_voice(
            chat_id=GROUP_ID,
            voice=message.voice.file_id,
        )
        message_type = "voice"
        file_id = message.voice.file_id
        text = None
        caption = None

    elif message.audio:
        sent = await context.bot.send_audio(
            chat_id=GROUP_ID,
            audio=message.audio.file_id,
            caption=message.caption,
        )
        message_type = "audio"
        file_id = message.audio.file_id
        text = None
        caption = message.caption

    elif message.video_note:
        sent = await context.bot.send_video_note(
            chat_id=GROUP_ID,
            video_note=message.video_note.file_id,
        )
        message_type = "video_note"
        file_id = message.video_note.file_id
        text = None
        caption = None

    elif message.animation:
        sent = await context.bot.send_animation(
            chat_id=GROUP_ID,
            animation=message.animation.file_id,
            caption=message.caption,
        )
        message_type = "animation"
        file_id = message.animation.file_id
        text = None
        caption = message.caption

    else:
        await message.reply_text("❌ هذا النوع غير مدعوم حالياً.")
        return

    save_message(
        user_id,
        sent.message_id,
        username=update.effective_user.username,
        first_name=update.effective_user.first_name,
        last_name=update.effective_user.last_name,
    )

    save_group_message(
        chat_id=GROUP_ID,
        message_id=sent.message_id,
        user_id=user_id,
        username=None,
        first_name=None,
        message_type=message_type,
        text=text,
        file_id=file_id,
        caption=caption,
    )

    await message.reply_text("✅ تم إرسال رسالتك بنجاح.")
