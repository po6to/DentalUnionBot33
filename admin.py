from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ApplicationHandlerStop

from config import GROUP_ID, OWNER_ID
from database import (
    get_user,
    get_user_info,
    ban_user,
    unban_user,
    save_message,
    save_group_message,
    get_recent_group_messages,
    get_all_users,
    register_user,
)


async def is_group_admin(context, user_id):
    member = await context.bot.get_chat_member(GROUP_ID, user_id)
    return member.status in ("administrator", "creator")


def _message_details(message):
    if message.text:
        return "text", None, message.text, None
    if message.photo:
        return "photo", message.photo[-1].file_id, None, message.caption
    if message.video:
        return "video", message.video.file_id, None, message.caption
    if message.document:
        return "document", message.document.file_id, None, message.caption
    if message.voice:
        return "voice", message.voice.file_id, None, None
    if message.audio:
        return "audio", message.audio.file_id, None, message.caption
    if message.animation:
        return "animation", message.animation.file_id, None, message.caption
    if message.video_note:
        return "video_note", message.video_note.file_id, None, None
    return "other", None, None, None


async def moderate_group_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message or update.effective_chat.id != GROUP_ID:
        return

    user = update.effective_user
    if not user:
        return

    try:
        admin = await is_group_admin(context, user.id)
    except Exception as e:
        print("ADMIN CHECK ERROR:", e)
        return

    if not admin:
        try:
            await message.delete()
            print(f"Deleted message from {user.id}")
        except Exception as e:
            print("DELETE ERROR:", e)
        return

    message_type, file_id, text, caption = _message_details(message)
    try:
        save_group_message(
            chat_id=GROUP_ID,
            message_id=message.message_id,
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            message_type=message_type,
            text=text,
            file_id=file_id,
            caption=caption,
        )
        print(f"Saved group message: {message.message_id}")
    except Exception as e:
        print("SAVE GROUP MESSAGE ERROR:", e)


async def handle_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message or not message.reply_to_message:
        return
    if update.effective_chat.id != GROUP_ID:
        return

    try:
        admin = await is_group_admin(context, update.effective_user.id)
    except Exception as e:
        print("ADMIN CHECK ERROR:", e)
        return

    if not admin:
        try:
            await message.delete()
        except Exception as e:
            print("DELETE ERROR:", e)
        return

    user_id = get_user(message.reply_to_message.message_id)
    if not user_id:
        return

    try:
        if message.text:
            sent = await context.bot.send_message(
                chat_id=user_id,
                text=f"💬 رد من إدارة اتحاد طب الأسنان\n\n{message.text}",
            )
        elif message.photo:
            sent = await context.bot.send_photo(chat_id=user_id, photo=message.photo[-1].file_id, caption=message.caption)
        elif message.video:
            sent = await context.bot.send_video(chat_id=user_id, video=message.video.file_id, caption=message.caption)
        elif message.document:
            sent = await context.bot.send_document(chat_id=user_id, document=message.document.file_id, caption=message.caption)
        elif message.voice:
            sent = await context.bot.send_voice(chat_id=user_id, voice=message.voice.file_id)
        elif message.audio:
            sent = await context.bot.send_audio(chat_id=user_id, audio=message.audio.file_id, caption=message.caption)
        elif message.animation:
            sent = await context.bot.send_animation(chat_id=user_id, animation=message.animation.file_id, caption=message.caption)
        elif message.video_note:
            sent = await context.bot.send_video_note(chat_id=user_id, video_note=message.video_note.file_id)
        else:
            return

        # Keep the group reply associated with the original anonymous user so
        # another admin reply to this same thread can still reach that user.
        reply_type, reply_file_id, reply_text, reply_caption = _message_details(message)
        save_group_message(
            chat_id=GROUP_ID,
            message_id=message.message_id,
            user_id=user_id,
            message_type=reply_type,
            text=reply_text,
            file_id=reply_file_id,
            caption=reply_caption,
        )
        # Allow future admin replies to this admin message to reach the same user.
        save_message(user_id, message.message_id)
        await message.reply_text("✅ تم إرسال الرد للمستخدم.")
    except Exception as e:
        print("ADMIN PRIVATE REPLY ERROR:", e)
        await message.reply_text("❌ حدث خطأ أثناء إرسال الرد.")


async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if update.effective_user.id != OWNER_ID or update.effective_chat.id != GROUP_ID:
        return
    if not message.reply_to_message:
        await message.reply_text("❌ استخدم الأمر بالرد على الرسالة المجهولة.")
        return

    user_id = get_user(message.reply_to_message.message_id)
    if not user_id:
        await message.reply_text("❌ لم أتمكن من العثور على المستخدم.")
        return

    ban_user(user_id)
    await message.reply_text("🚫 تم حظر المستخدم بنجاح.")


async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if update.effective_user.id != OWNER_ID or update.effective_chat.id != GROUP_ID:
        return
    if not message.reply_to_message:
        await message.reply_text("❌ استخدم الأمر بالرد على الرسالة المجهولة.")
        return

    user_id = get_user(message.reply_to_message.message_id)
    if not user_id:
        await message.reply_text("❌ لم أتمكن من العثور على المستخدم.")
        return

    unban_user(user_id)
    await message.reply_text("✅ تم فك حظر المستخدم.")


async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != OWNER_ID:
        await update.message.reply_text("❌ هذا الأمر متاح لمالك البوت فقط.")
        return

    users = get_all_users()
    if not users:
        await update.message.reply_text("👥 لا يوجد مستخدمون مسجلون حتى الآن.")
        return

    lines = [f"👥 عدد المستخدمين: {len(users)}", ""]
    for user_id, username, first_name, last_name, is_banned in users:
        name = " ".join(x for x in [first_name, last_name] if x) or "بدون اسم محفوظ"
        handle = f"@{username}" if username else "بدون username"
        status = " 🚫 محظور" if is_banned else ""
        lines.append(f"• {name} | {handle} | ID: {user_id}{status}")

    text = "\n".join(lines)
    chunk = ""
    for line in text.split("\n"):
        candidate = line if not chunk else chunk + "\n" + line
        if len(candidate) > 3500:
            await update.message.reply_text(chunk)
            chunk = line
        else:
            chunk = candidate
    if chunk:
        await update.message.reply_text(chunk)


async def who_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != OWNER_ID:
        await update.message.reply_text("❌ هذا الأمر متاح لمالك البوت فقط.")
        return

    if not context.args:
        await update.message.reply_text("ℹ️ الاستخدام:\n/who 123456789")
        return

    try:
        user_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ الرقم التعريفي يجب أن يكون رقمًا صحيحًا.")
        return

    row = get_user_info(user_id)
    if not row:
        await update.message.reply_text(
            "❌ هذا المستخدم غير موجود في قاعدة بيانات البوت.\n"
            "لا يمكن معرفة اسمه من الـ ID وحده إذا لم يسبق له التفاعل مع البوت."
        )
        return

    _, username, first_name, last_name, is_banned, updated_at = row
    name = " ".join(x for x in [first_name, last_name] if x) or "غير معروف"
    handle = f"@{username}" if username else "لا يوجد username"
    status = "🚫 محظور" if is_banned else "✅ غير محظور"

    await update.message.reply_text(
        f"👤 معلومات المستخدم\n\n"
        f"الاسم: {name}\n"
        f"Username: {handle}\n"
        f"ID: {user_id}\n"
        f"الحالة: {status}\n"
        f"آخر تحديث: {updated_at or 'غير معروف'}"
    )


def _menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🆕 إرسال رسالة جديدة", callback_data="admin_new_message")],
        [InlineKeyboardButton("↩️ الرد على رسالة موجودة", callback_data="admin_reply_existing")],
    ])


async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    user = update.effective_user
    if user:
        register_user(user.id, user.username, user.first_name, user.last_name)

    await update.message.reply_text(
        "📢 إرسال للمجموعة\n\nاختر العملية التي تريد تنفيذها:",
        reply_markup=_menu_keyboard(),
    )


async def start_new_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["admin_new_message"] = True
    context.user_data.pop("admin_reply_target", None)
    await query.edit_message_text(
        "✍️ اكتب الآن الرسالة التي تريد إرسالها للمجموعة.\n\n"
        "يمكنك إرسال نص، صورة، فيديو، ملف، صوت... إلخ."
    )


async def show_recent_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    rows = get_recent_group_messages(50)
    if not rows:
        await query.edit_message_text(
            "❌ لا توجد رسائل محفوظة حتى الآن.\n\n"
            "الرسائل الجديدة سيتم حفظها تلقائيًا."
        )
        return

    keyboard = []
    for row in rows:
        chat_id, message_id, sender_id, username, first_name, message_type, text, file_id, caption, created_at = row
        if text:
            title = text.replace("\n", " ")[:35]
        elif caption:
            title = caption.replace("\n", " ")[:35]
        else:
            title = {
                "photo": "📷 صورة",
                "video": "🎥 فيديو",
                "document": "📎 ملف",
                "voice": "🎤 صوت",
                "audio": "🎵 صوت",
                "animation": "🎞️ GIF",
                "video_note": "⭕ فيديو دائري",
                "text": "📝 نص",
            }.get(message_type, "📨 رسالة")

        keyboard.append([InlineKeyboardButton(
            f"↩️ {title}", callback_data=f"reply_target:{message_id}"
        )])

    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="admin_back")])
    await query.edit_message_text(
        "↩️ اختر الرسالة التي تريد الرد عليها:\n\nآخر 50 رسالة محفوظة:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def select_reply_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    try:
        message_id = int(query.data.split(":", 1)[1])
    except Exception:
        await query.edit_message_text("❌ حدث خطأ في تحديد الرسالة.")
        return

    context.user_data["admin_reply_target"] = message_id
    context.user_data.pop("admin_new_message", None)
    await query.edit_message_text(
        "✍️ اكتب الآن الرد الذي تريد إرساله.\n\n"
        "يمكنك إرسال نص، صورة، فيديو، ملف، صوت... إلخ."
    )


async def admin_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.pop("admin_new_message", None)
    context.user_data.pop("admin_reply_target", None)
    await query.edit_message_text(
        "📢 إرسال للمجموعة\n\nاختر العملية التي تريد تنفيذها:",
        reply_markup=_menu_keyboard(),
    )


async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return

    data = query.data or ""
    print(f"CALLBACK RECEIVED: {data} FROM {query.from_user.id}")

    if data == "admin_new_message":
        await start_new_message(update, context)
    elif data == "admin_reply_existing":
        await show_recent_messages(update, context)
    elif data.startswith("reply_target:"):
        await select_reply_target(update, context)
    elif data == "admin_back":
        await admin_back(update, context)
    else:
        await query.answer("❌ خيار غير معروف.")


async def handle_admin_private_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message or update.effective_chat.type != "private":
        return

    user = update.effective_user
    if user:
        register_user(user.id, user.username, user.first_name, user.last_name)

    target_id = context.user_data.get("admin_reply_target")

    if target_id:
        try:
            if message.text:
                sent = await context.bot.send_message(
                    chat_id=GROUP_ID, text=message.text, reply_to_message_id=target_id
                )
            elif message.photo:
                sent = await context.bot.send_photo(
                    chat_id=GROUP_ID, photo=message.photo[-1].file_id,
                    caption=message.caption, reply_to_message_id=target_id
                )
            elif message.video:
                sent = await context.bot.send_video(
                    chat_id=GROUP_ID, video=message.video.file_id,
                    caption=message.caption, reply_to_message_id=target_id
                )
            elif message.document:
                sent = await context.bot.send_document(
                    chat_id=GROUP_ID, document=message.document.file_id,
                    caption=message.caption, reply_to_message_id=target_id
                )
            elif message.voice:
                sent = await context.bot.send_voice(
                    chat_id=GROUP_ID, voice=message.voice.file_id,
                    reply_to_message_id=target_id
                )
            elif message.audio:
                sent = await context.bot.send_audio(
                    chat_id=GROUP_ID, audio=message.audio.file_id,
                    caption=message.caption, reply_to_message_id=target_id
                )
            elif message.animation:
                sent = await context.bot.send_animation(
                    chat_id=GROUP_ID, animation=message.animation.file_id,
                    caption=message.caption, reply_to_message_id=target_id
                )
            elif message.video_note:
                sent = await context.bot.send_video_note(
                    chat_id=GROUP_ID, video_note=message.video_note.file_id,
                    reply_to_message_id=target_id
                )
            else:
                await message.reply_text("❌ هذا النوع غير مدعوم حاليًا.")
                raise ApplicationHandlerStop

            message_type, file_id, text, caption = _message_details(message)
            save_message(
                user.id, sent.message_id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
            )
            save_group_message(
                chat_id=GROUP_ID,
                message_id=sent.message_id,
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                message_type=message_type,
                text=text,
                file_id=file_id,
                caption=caption,
            )

            context.user_data.pop("admin_reply_target", None)
            await message.reply_text("✅ تم إرسال الرد للمجموعة.")
        except ApplicationHandlerStop:
            raise
        except Exception as e:
            print("GROUP REPLY ERROR:", e)
            await message.reply_text("❌ حدث خطأ أثناء إرسال الرد.")
        raise ApplicationHandlerStop

    if context.user_data.get("admin_new_message"):
        try:
            if message.text:
                sent = await context.bot.send_message(chat_id=GROUP_ID, text=message.text)
            elif message.photo:
                sent = await context.bot.send_photo(chat_id=GROUP_ID, photo=message.photo[-1].file_id, caption=message.caption)
            elif message.video:
                sent = await context.bot.send_video(chat_id=GROUP_ID, video=message.video.file_id, caption=message.caption)
            elif message.document:
                sent = await context.bot.send_document(chat_id=GROUP_ID, document=message.document.file_id, caption=message.caption)
            elif message.voice:
                sent = await context.bot.send_voice(chat_id=GROUP_ID, voice=message.voice.file_id)
            elif message.audio:
                sent = await context.bot.send_audio(chat_id=GROUP_ID, audio=message.audio.file_id, caption=message.caption)
            elif message.animation:
                sent = await context.bot.send_animation(chat_id=GROUP_ID, animation=message.animation.file_id, caption=message.caption)
            elif message.video_note:
                sent = await context.bot.send_video_note(chat_id=GROUP_ID, video_note=message.video_note.file_id)
            else:
                await message.reply_text("❌ هذا النوع غير مدعوم حاليًا.")
                raise ApplicationHandlerStop

            message_type, file_id, text, caption = _message_details(message)
            save_group_message(
                chat_id=GROUP_ID,
                message_id=sent.message_id,
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                message_type=message_type,
                text=text,
                file_id=file_id,
                caption=caption,
            )
            context.user_data.pop("admin_new_message", None)
            await message.reply_text("✅ تم إرسال الرسالة للمجموعة.")
        except ApplicationHandlerStop:
            raise
        except Exception as e:
            print("NEW GROUP MESSAGE ERROR:", e)
            await message.reply_text("❌ حدث خطأ أثناء إرسال الرسالة.")
        raise ApplicationHandlerStop
