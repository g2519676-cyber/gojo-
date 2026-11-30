import telebot
import time
import os
import subprocess
import psutil
import re
import json
import sys
import zipfile
import shutil
import tempfile
from telebot import types

# --- Configuration ---
API_TOKEN = "8930032254:AAEurT17ZnTfEJgmPPW088diJfJsQSxg2g4"
ADMIN_ID = 8688472279
OWNER_ID = 8688472279
CHANNEL_ID = "@anandkeng"
bot = telebot.TeleBot(API_TOKEN)

DB_FILE = "users_data.json"
SETTINGS_FILE = "bot_settings.json"
DEPLOY_DIR = "deployed_bots"

if not os.path.exists(DEPLOY_DIR):
    os.makedirs(DEPLOY_DIR)

# --- Persistence Functions ---
def save_db():
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_db, f, ensure_ascii=False, indent=4)

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_settings():
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, ensure_ascii=False, indent=4)

def load_settings():
    default = {
        "points_per_referral": 2,
        "hosting_cost": 4,
        "maintenance": False,
        "welcome_video": None
    }
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return default
    return default

users_db = load_db()
settings = load_settings()
running_processes = {}
pending_files = {}  # Pending file approval queue


# --- Execution Logic & Error Catching ---
def run_user_file(f_path, user_id, f_name):
    ext = os.path.splitext(f_name)[1].lower()
    cmd = [sys.executable, f_path] if ext == '.py' else ['node', f_path]
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        running_processes[f_path] = process

        time.sleep(3)
        if process.poll() is not None:
            _, stderr = process.communicate()
            error_msg = stderr if stderr else "Exited with unknown error."
            bot.send_message(
                user_id,
                f"⚠️ **ʏᴏᴜʀ ʙᴏᴛ ʜᴀs ᴀ ʀᴜɴᴛɪᴍᴇ ᴇʀʀᴏʀ!**\n\n"
                f"📄 ꜰɪʟᴇ: `{f_name}`\n"
                f"🛑 ᴇʀʀᴏʀ ʟᴏɢ:\n`{error_msg[:3000]}`",
                parse_mode="Markdown"
            )
            if f_path in running_processes:
                del running_processes[f_path]
            return False
        return True
    except Exception as e:
        bot.send_message(user_id, f"❌ sᴇʀᴠᴇʀ ᴇʀʀᴏʀ: {e}")
        return False


def finalize_deployed_file(f_path, uid, f_name, target_chat_id, prog_msg_id=None, charge_points=True):
    """Run deployed file, deduct points if required, and save record."""
    if not os.path.isdir(f_path):
        with open(f_path, 'r', encoding='utf-8', errors='replace') as f:
            libs = re.findall(r'^(?:import|from)\s+([\w\d_]+)', f.read(), re.MULTILINE)
        for lib in set(libs):
            if lib not in ['os', 'sys', 'time']:
                subprocess.run([sys.executable, '-m', 'pip', 'install', lib], stderr=subprocess.DEVNULL)

    if run_user_file(f_path, int(uid), f_name):
        uid_str = str(uid)
        if uid_str not in users_db:
            users_db[uid_str] = {'points': 10, 'files': []}
        if charge_points and int(uid) != OWNER_ID:
            users_db[uid_str]['points'] = max(0, users_db[uid_str].get('points', 0) - settings['hosting_cost'])
        if f_name not in users_db[uid_str]['files']:
            users_db[uid_str]['files'].append(f_name)
        save_db()
        success_text = f"🚀 sᴜᴄᴄᴇss: `{f_name}` ɪs ɴᴏᴡ ʟɪᴠᴇ!"
        if prog_msg_id:
            try:
                bot.edit_message_text(success_text, target_chat_id, prog_msg_id, parse_mode="Markdown")
                return
            except Exception:
                pass
        bot.send_message(target_chat_id, success_text, parse_mode="Markdown")


# --- UI Designs (Stylized / CMD Font) ---
def get_welcome_text(message):
    user = message.from_user
    points = users_db.get(str(user.id), {}).get('points', 0)
    status = 'ᴏɴʟɪɴᴇ ✅' if not settings.get('maintenance') else 'ᴍᴀɪɴᴛᴇɴᴀɴᴄᴇ ⚠️'
    return (
        "┏━━━━━━━━━━━━━━━━━┓\n"
        "┃ ⚡ ʀ ʙᴏᴛ ᴘʀᴇᴍɪᴜᴍ ʜᴏsᴛɪɴɢ ʙᴏᴛ ⚡\n"
        "┃          ᴘʀᴇᴍɪᴜᴍ 24/7          ┃\n"
        "┗━━━━━━━━━━━━━━━━━┛\n"
        f"┃ 👋 ᴡᴇʟᴄᴏᴍᴇ: {user.first_name.upper()} 𓇻\n"
        "┃\n"
        "┃ 📤 ᴅᴇᴘʟᴏʏ ᴘʏᴛʜᴏɴ & ᴊs & ᴢɪᴘ\n"
        "┃ 🚀 ᴀᴜᴛᴏ ᴅᴇᴘᴇɴᴅᴇɴᴄɪᴇs\n"
        "┃ 🔍 ʀᴇᴀʟ-ᴛɪᴍᴇ ʟᴏɢs\n"
        "┃ ⚡ 24/7 ᴜᴘᴛɪᴍᴇ ᴀᴄᴛɪᴠᴇ\n"
        "┣━━━━━━━━━━━━━━━━━┫\n"
        f"┃ 🆔 ɪᴅ   : {user.id}\n"
        f"┃ 💰 ᴘᴛs  : {points}\n"
        f"┃ ⚡ sᴛᴀᴛ : {status}\n"
        f"┃ 🏆 ᴘʟᴀɴ : ᴘʀᴇᴍɪᴜᴍ ᴜsᴇʀ\n"
        "┗━━━━━━━━━━━━━━━━━┛\n\n"
        "👇 ᴜsᴇ ʙᴜᴛᴛᴏɴs ʙᴇʟᴏᴡ ᴛᴏ ᴍᴀɴᴀɢᴇ!"
    )


def main_keyboard(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(types.KeyboardButton("𝐔ᴘᴅᴀᴛᴇs 𝐂ʜᴀɴɴᴇʟ 📢"))
    markup.add(types.KeyboardButton("𝐔ᴘʟᴏᴀᴅ 𝐅ɪʟᴇ 📤"), types.KeyboardButton("𝐂ʜᴇᴄᴋ 𝐅ɪʟᴇs 📂"))
    markup.add(types.KeyboardButton("𝐌ʏ 𝐏ᴏɪɴᴛs 💰"), types.KeyboardButton("𝐑ᴇꜰᴇʀʀᴀʟ 𝐋ɪɴᴋ 🔗"))
    markup.add(types.KeyboardButton("𝐒ᴛᴀᴛɪsᴛɪᴄs 📊"), types.KeyboardButton("𝐂ᴏɴᴛᴀᴄᴛ 𝐎ᴡɴᴇʀ 📞"))
    if user_id in (ADMIN_ID, OWNER_ID):
        markup.add(
            types.KeyboardButton("𝐀ᴅᴍɪɴ 𝐏ᴀɴᴇʟ 👑"),
            types.KeyboardButton("𝐀ʟʟ 𝐅ɪʟᴇs 𝐂ᴏɴᴛʀᴏʟ 🌍"),
            types.KeyboardButton("𝐏ᴇɴᴅɪɴɢ 𝐅ɪʟᴇs 📋")
        )
    return markup


def admin_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=1)
    m_text = "🔴 ᴍᴀɪɴᴛᴇɴᴀɴᴄᴇ: ᴏɴ" if settings['maintenance'] else "🟢 ᴍᴀɪɴᴛᴇɴᴀɴᴄᴇ: ᴏꜰꜰ"
    markup.add(
        types.InlineKeyboardButton("➕ ᴀᴅᴅ ᴘᴏɪɴᴛs", callback_data="adm_add_pts"),
        types.InlineKeyboardButton("📢 ʙʀᴏᴀᴅᴄᴀsᴛ ᴍᴇssᴀɢᴇ", callback_data="adm_broadcast"),
        types.InlineKeyboardButton("📋 ᴘᴇɴᴅɪɴɢ ꜰɪʟᴇs", callback_data="adm_pending_files"),
        types.InlineKeyboardButton("🎥 sᴇᴛ ᴡᴇʟᴄᴏᴍᴇ ᴠɪᴅᴇᴏ", callback_data="adm_set_video")
    )
    if settings.get('welcome_video'):
        markup.add(types.InlineKeyboardButton("❌ ʀᴇᴍᴏᴠᴇ ᴡᴇʟᴄᴏᴍᴇ ᴠɪᴅᴇᴏ", callback_data="adm_del_video"))
    markup.add(types.InlineKeyboardButton(m_text, callback_data="adm_toggle_maint"))
    markup.add(types.InlineKeyboardButton("🖥 sᴇʀᴠᴇʀ sᴛᴀᴛs", callback_data="adm_stats"))
    return markup


# --- File Approval System ---
def handle_file_approval(call):
    global pending_files

    if call.from_user.id not in (ADMIN_ID, OWNER_ID):
        bot.answer_callback_query(call.id, "❌ ɴᴏᴛ ᴀᴜᴛʜᴏʀɪᴢᴇᴅ!", show_alert=True)
        return

    action, request_id = call.data.split("_", 1)

    if request_id not in pending_files:
        bot.answer_callback_query(call.id, "⚠️ ʀᴇǫᴜᴇsᴛ ᴇxᴘɪʀᴇᴅ ᴏʀ ᴀʟʀᴇᴀᴅʏ ʜᴀɴᴅʟᴇᴅ!", show_alert=True)
        return

    file_data = pending_files[request_id]
    user_id = file_data["user_id"]
    chat_id = file_data["chat_id"]
    f_name = file_data["file_name"]
    content = file_data["content"]

    if action == "reject":
        bot.send_message(chat_id, f"❌ ʏᴏᴜʀ ꜰɪʟᴇ `{f_name}` ᴡᴀs ʀᴇᴊᴇᴄᴛᴇᴅ ʙʏ ᴀᴅᴍɪɴ.", parse_mode="Markdown")
        bot.edit_message_text(f"❌ ʀᴇᴊᴇᴄᴛᴇᴅ: `{f_name}` (ᴜsᴇʀ `{user_id}`)", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
        del pending_files[request_id]
        bot.answer_callback_query(call.id, "ʀᴇᴊᴇᴄᴛᴇᴅ")
        return

    prog = bot.send_message(call.message.chat.id, f"⏳ ᴀᴘᴘʀᴏᴠɪɴɢ & ᴅᴇᴘʟᴏʏɪɴɢ `{f_name}`...", parse_mode="Markdown")
    try:
        f_path = os.path.normpath(os.path.join(DEPLOY_DIR, f"{user_id}_{f_name}"))
        with open(f_path, 'wb') as f:
            f.write(content)

        if f_name.endswith('.zip'):
            extract_dir = os.path.join(DEPLOY_DIR, f"{user_id}_{f_name[:-4]}")
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            with zipfile.ZipFile(f_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            os.remove(f_path)
            f_path = extract_dir

        finalize_deployed_file(f_path, user_id, chat_id=chat_id, f_name=f_name, prog_msg_id=prog.message_id, charge_points=True)
        bot.send_message(chat_id, f"✅ ʏᴏᴜʀ ꜰɪʟᴇ `{f_name}` ʜᴀs ʙᴇᴇɴ ᴀᴘᴘʀᴏᴠᴇᴅ ᴀɴᴅ ᴅᴇᴘʟᴏʏᴇᴅ!", parse_mode="Markdown")
        bot.edit_message_text(f"✅ ᴀᴘᴘʀᴏᴠᴇᴅ & ʟɪᴠᴇ: `{f_name}` (ᴜsᴇʀ `{user_id}`)", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
        bot.answer_callback_query(call.id, "ᴀᴘᴘʀᴏᴠᴇᴅ")
    except Exception as e:
        bot.send_message(chat_id, f"❌ ᴅᴇᴘʟᴏʏ ᴇʀʀᴏʀ: {e}")
        bot.send_message(call.message.chat.id, f"❌ ᴀᴘᴘʀᴏᴠᴀʟ ꜰᴀɪʟᴇᴅ ꜰᴏʀ `{f_name}`: {e}", parse_mode="Markdown")
    finally:
        if request_id in pending_files:
            del pending_files[request_id]


def show_pending_files(chat_id):
    if not pending_files:
        bot.send_message(chat_id, "📋 ɴᴏ ᴘᴇɴᴅɪɴɢ ꜰɪʟᴇ ᴀᴘᴘʀᴏᴠᴀʟs.")
        return
    for req_id, fdata in list(pending_files.items()):
        markup = types.InlineKeyboardMarkup()
        markup.row(
            types.InlineKeyboardButton("✅ ᴀᴘᴘʀᴏᴠᴇ", callback_data=f"approve_{req_id}"),
            types.InlineKeyboardButton("❌ ʀᴇᴊᴇᴄᴛ", callback_data=f"reject_{req_id}")
        )
        bot.send_message(
            chat_id,
            f"📥 <b>ᴘᴇɴᴅɪɴɢ ꜰɪʟᴇ ʀᴇǫᴜᴇsᴛ</b>\n\n"
            f"👤 <b>ᴜsᴇʀ ɪᴅ:</b> <code>{fdata['user_id']}</code>\n"
            f"📄 <b>ꜰɪʟᴇ:</b> <code>{fdata['file_name']}</code>",
            reply_markup=markup,
            parse_mode="HTML"
        )


# --- Handlers ---
@bot.message_handler(commands=['start'])
def start(message):
    uid = str(message.from_user.id)
    if settings['maintenance'] and message.from_user.id not in (ADMIN_ID, OWNER_ID):
        return bot.send_message(message.chat.id, "⚠️ **sʏsᴛᴇᴍ ɪs ᴜɴᴅᴇʀ ᴍᴀɪɴᴛᴇɴᴀɴᴄᴇ.**", parse_mode="Markdown")

    is_new = uid not in users_db
    if is_new:
        users_db[uid] = {'points': 10, 'files': []}
        params = message.text.split()
        if len(params) > 1:
            ref_id = params[1]
            if ref_id in users_db and ref_id != uid:
                users_db[ref_id]['points'] += settings.get('points_per_referral', 2)
                try:
                    bot.send_message(
                        int(ref_id),
                        f"🎁 **ʀᴇꜰᴇʀʀᴀʟ ʙᴏɴᴜs!** ᴜsᴇʀ `{uid}` ᴊᴏɪɴᴇᴅ. +`{settings['points_per_referral']}` ᴘᴛs!",
                        parse_mode="Markdown"
                    )
                except Exception:
                    pass
        save_db()

    caption = get_welcome_text(message)
    video = settings.get('welcome_video')
    if video:
        try:
            bot.send_video(message.chat.id, video, caption=caption, reply_markup=main_keyboard(message.from_user.id))
        except Exception:
            bot.send_message(message.chat.id, caption, reply_markup=main_keyboard(message.from_user.id))
    else:
        bot.send_message(message.chat.id, caption, reply_markup=main_keyboard(message.from_user.id))


@bot.message_handler(func=lambda m: m.text == "𝐑ᴇꜰᴇʀʀᴀʟ 𝐋ɪɴᴋ 🔗")
def referral_link(message):
    bot_info = bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start={message.from_user.id}"
    bot.send_message(
        message.chat.id,
        f"🔗 **ʏᴏᴜʀ ʀᴇꜰᴇʀʀᴀʟ ʟɪɴᴋ:**\n\n`{ref_link}`\n\n"
        f"sʜᴀʀᴇ ᴛᴏ ɢᴇᴛ **{settings['points_per_referral']} ᴘᴏɪɴᴛs** ᴘᴇʀ ɴᴇᴡ ᴜsᴇʀ!",
        parse_mode="Markdown"
    )


@bot.message_handler(func=lambda m: m.text == "𝐂ʜᴇᴄᴋ 𝐅ɪʟᴇs 📂")
def show_my_files(message):
    uid = str(message.from_user.id)
    files = users_db.get(uid, {}).get('files', [])
    if not files:
        return bot.send_message(message.chat.id, "❌ ɴᴏ ᴅᴇᴘʟᴏʏᴇᴅ ꜰɪʟᴇs.")
    for f_name in files:
        f_path = os.path.normpath(os.path.join(DEPLOY_DIR, f"{uid}_{f_name}"))
        status = "🟢 ʀᴜɴɴɪɴɢ" if f_path in running_processes and running_processes[f_path].poll() is None else "🔴 sᴛᴏᴘᴘᴇᴅ"
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("▶️ ʀᴜɴ", callback_data=f"run_{f_name}_{uid}"),
            types.InlineKeyboardButton("⏸ sᴛᴏᴘ", callback_data=f"stop_{f_name}_{uid}")
        )
        markup.add(
            types.InlineKeyboardButton("📥 ᴅᴏᴡɴʟᴏᴀᴅ", callback_data=f"down_{f_name}_{uid}"),
            types.InlineKeyboardButton("❌ ᴅᴇʟᴇᴛᴇ", callback_data=f"del_{f_name}_{uid}")
        )
        bot.send_message(message.chat.id, f"📄 `{f_name}`\nsᴛᴀᴛᴜs: {status}", reply_markup=markup, parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == "𝐀ʟʟ 𝐅ɪʟᴇs 𝐂ᴏɴᴛʀᴏʟ 🌍" and m.from_user.id in (ADMIN_ID, OWNER_ID))
def admin_files_control(message):
    bot.send_message(message.chat.id, "🔍 **ɢʟᴏʙᴀʟ ꜰɪʟᴇ ᴄᴏɴᴛʀᴏʟ:**", parse_mode="Markdown")
    for target_uid, data in users_db.items():
        for f_name in data.get('files', []):
            f_path = os.path.normpath(os.path.join(DEPLOY_DIR, f"{target_uid}_{f_name}"))
            status = "🟢" if f_path in running_processes and running_processes[f_path].poll() is None else "🔴"
            markup = types.InlineKeyboardMarkup(row_width=2)
            markup.add(
                types.InlineKeyboardButton("▶️ ʀᴜɴ", callback_data=f"run_{f_name}_{target_uid}"),
                types.InlineKeyboardButton("⏸ sᴛᴏᴘ", callback_data=f"stop_{f_name}_{target_uid}"),
                types.InlineKeyboardButton("📥 ᴅᴏᴡɴʟᴏᴀᴅ", callback_data=f"down_{f_name}_{target_uid}"),
                types.InlineKeyboardButton("❌ ᴅᴇʟᴇᴛᴇ", callback_data=f"del_{f_name}_{target_uid}")
            )
            bot.send_message(message.chat.id, f"👤 ᴜsᴇʀ: `{target_uid}`\n📄 ꜰɪʟᴇ: `{f_name}` {status}", reply_markup=markup, parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == "𝐏ᴇɴᴅɪɴɢ 𝐅ɪʟᴇs 📋" and m.from_user.id in (ADMIN_ID, OWNER_ID))
def pending_files_button(message):
    show_pending_files(message.chat.id)


@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    uid = str(call.from_user.id)
    data = call.data

    if data.startswith("approve_") or data.startswith("reject_"):
        handle_file_approval(call)
        return

    if "_" in data and not data.startswith("adm_"):
        parts = data.split("_")
        action, f_name, target_uid = parts[0], "_".join(parts[1:-1]), parts[-1]
        f_path = os.path.normpath(os.path.join(DEPLOY_DIR, f"{target_uid}_{f_name}"))

        if action == "stop" and f_path in running_processes:
            running_processes[f_path].terminate()
            del running_processes[f_path]
            bot.answer_callback_query(call.id, "sᴛᴏᴘᴘᴇᴅ")
        elif action == "run":
            if run_user_file(f_path, int(target_uid), f_name):
                bot.answer_callback_query(call.id, "ʀᴜɴɴɪɴɢ")
        elif action == "down":
            if os.path.exists(f_path):
                with open(f_path, 'rb') as f:
                    bot.send_document(call.message.chat.id, f)
            else:
                bot.answer_callback_query(call.id, "ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ!")
        elif action == "del":
            if f_path in running_processes:
                running_processes[f_path].terminate()
                del running_processes[f_path]
            if os.path.exists(f_path):
                os.remove(f_path)
            if target_uid in users_db and f_name in users_db[target_uid]['files']:
                users_db[target_uid]['files'].remove(f_name)
            save_db()
            bot.delete_message(call.message.chat.id, call.message.message_id)

    if call.from_user.id in (ADMIN_ID, OWNER_ID):
        if data == "adm_toggle_maint":
            settings['maintenance'] = not settings['maintenance']
            save_settings()
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=admin_keyboard())
        elif data == "adm_pending_files":
            bot.answer_callback_query(call.id)
            show_pending_files(call.message.chat.id)
        elif data == "adm_broadcast":
            msg = bot.send_message(call.message.chat.id, "📝 sᴇɴᴅ ᴛʜᴇ ᴍᴇssᴀɢᴇ ᴛᴏ ʙʀᴏᴀᴅᴄᴀsᴛ:")
            bot.register_next_step_handler(msg, broadcast_logic)
        elif data == "adm_del_video":
            settings['welcome_video'] = None
            save_settings()
            bot.answer_callback_query(call.id, "ᴡᴇʟᴄᴏᴍᴇ ᴠɪᴅᴇᴏ ᴅᴇʟᴇᴛᴇᴅ.")
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=admin_keyboard())
        elif data == "adm_set_video":
            msg = bot.send_message(call.message.chat.id, "📹 sᴇɴᴅ ᴍᴇ ᴛʜᴇ ᴠɪᴅᴇᴏ:")
            bot.register_next_step_handler(msg, save_video_logic)
        elif data == "adm_add_pts":
            msg = bot.send_message(call.message.chat.id, "👤 sᴇɴᴅ ᴜsᴇʀ ɪᴅ ᴛᴏ ᴀᴅᴅ ᴘᴏɪɴᴛs:")
            bot.register_next_step_handler(
                msg,
                lambda m: bot.register_next_step_handler(
                    bot.send_message(m.chat.id, "💰 ʜᴏᴡ ᴍᴀɴʏ ᴘᴏɪɴᴛs?"),
                    lambda p: admin_add_pts(m.text, p.text, m.chat.id)
                )
            )
        elif data == "adm_stats":
            bot.answer_callback_query(
                call.id,
                f"ᴄᴘᴜ: {psutil.cpu_percent()}% | ʀᴀᴍ: {psutil.virtual_memory().percent}%",
                show_alert=True
            )


def broadcast_logic(message):
    text = message.text
    count = 0
    for uid in users_db:
        try:
            bot.send_message(int(uid), f"📢 **ᴀɴɴᴏᴜɴᴄᴇᴍᴇɴᴛ:**\n\n{text}", parse_mode="Markdown")
            count += 1
        except Exception:
            pass
    bot.send_message(message.chat.id, f"✅ ᴍᴇssᴀɢᴇ sᴇɴᴛ ᴛᴏ `{count}` ᴜsᴇʀs.", parse_mode="Markdown")


def admin_add_pts(target, points, chat_id):
    try:
        if target in users_db:
            users_db[target]['points'] += int(points)
            save_db()
            bot.send_message(chat_id, f"✅ ᴅᴏɴᴇ! ᴀᴅᴅᴇᴅ `{points}` ᴛᴏ `{target}`", parse_mode="Markdown")
        else:
            bot.send_message(chat_id, "❌ ᴜsᴇʀ ɴᴏᴛ ꜰᴏᴜɴᴅ.")
    except Exception:
        bot.send_message(chat_id, "❌ ɪɴᴠᴀʟɪᴅ ɪɴᴘᴜᴛ.")


def save_video_logic(message):
    if message.video:
        settings['welcome_video'] = message.video.file_id
        save_settings()
        bot.send_message(message.chat.id, "✅ ᴡᴇʟᴄᴏᴍᴇ ᴠɪᴅᴇᴏ sᴇᴛ!")
    else:
        bot.send_message(message.chat.id, "❌ ɴᴏᴛ ᴀ ᴠɪᴅᴇᴏ.")


@bot.message_handler(func=lambda m: m.text == "𝐔ᴘʟᴏᴀᴅ 𝐅ɪʟᴇ 📤")
def start_deployment(message):
    if message.from_user.id not in (ADMIN_ID, OWNER_ID):
        if users_db.get(str(message.from_user.id), {}).get('points', 0) < settings['hosting_cost']:
            return bot.send_message(message.chat.id, f"❌ ɴᴇᴇᴅ `{settings['hosting_cost']}` ᴘᴏɪɴᴛs.", parse_mode="Markdown")
    msg = bot.send_message(message.chat.id, "📤 sᴇɴᴅ ʏᴏᴜʀ ꜰɪʟᴇ (`.py`, `.js` ᴏʀ `.zip`):", parse_mode="Markdown")
    bot.register_next_step_handler(msg, process_upload)


def process_upload(message):
    if not message.document:
        return bot.send_message(message.chat.id, "❌ ᴘʟᴇᴀsᴇ sᴇɴᴅ ᴀ ᴠᴀʟɪᴅ ꜰɪʟᴇ.")
    f_name, uid = message.document.file_name, str(message.from_user.id)
    prog = bot.send_message(message.chat.id, "⏳ ᴘʀᴏᴄᴇssɪɴɢ ꜰɪʟᴇ...")
    try:
        f_info = bot.get_file(message.document.file_id)
        file_content = bot.download_file(f_info.file_path)

        # Owner / Admin deploys directly; normal users go to approval queue
        if message.from_user.id in (ADMIN_ID, OWNER_ID):
            f_path = os.path.normpath(os.path.join(DEPLOY_DIR, f"{uid}_{f_name}"))
            with open(f_path, 'wb') as f:
                f.write(file_content)

            if f_name.endswith('.zip'):
                extract_dir = os.path.join(DEPLOY_DIR, f"{uid}_{f_name[:-4]}")
                if os.path.exists(extract_dir):
                    shutil.rmtree(extract_dir)
                with zipfile.ZipFile(f_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                os.remove(f_path)
                f_path = extract_dir

            finalize_deployed_file(f_path, uid, message.chat.id, f_name, prog_msg_id=prog.message_id, charge_points=False)
            return

        request_id = f"{uid}_{int(time.time())}"
        pending_files[request_id] = {
            "user_id": int(uid),
            "chat_id": message.chat.id,
            "file_name": f_name,
            "content": file_content
        }

        markup = types.InlineKeyboardMarkup()
        markup.row(
            types.InlineKeyboardButton("✅ ᴀᴘᴘʀᴏᴠᴇ", callback_data=f"approve_{request_id}"),
            types.InlineKeyboardButton("❌ ʀᴇᴊᴇᴄᴛ", callback_data=f"reject_{request_id}")
        )

        try:
            bot.forward_message(OWNER_ID, message.chat.id, message.message_id)
        except Exception:
            pass

        bot.send_message(
            OWNER_ID,
            f"📥 **ɴᴇᴡ ꜰɪʟᴇ ᴀᴘᴘʀᴏᴠᴀʟ ʀᴇǫᴜᴇsᴛ**\n\n"
            f"👤 **ᴜsᴇʀ:** {message.from_user.first_name}\n"
            f"🆔 **ᴜsᴇʀ ɪᴅ:** `{uid}`\n"
            f"📄 **ꜰɪʟᴇ:** `{f_name}`",
            reply_markup=markup,
            parse_mode="Markdown"
        )
        bot.edit_message_text("⏳ ꜰɪʟᴇ sᴇɴᴛ ᴛᴏ ᴀᴅᴍɪɴ ꜰᴏʀ ᴀᴘᴘʀᴏᴠᴀʟ.", message.chat.id, prog.message_id)
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ ᴇʀʀᴏʀ: {e}")


@bot.message_handler(func=lambda m: m.text == "𝐌ʏ 𝐏ᴏɪɴᴛs 💰")
def my_pts(message):
    pts = users_db.get(str(message.from_user.id), {}).get('points', 0)
    bot.send_message(message.chat.id, f"💰 ʙᴀʟᴀɴᴄᴇ: **{pts} ᴘᴏɪɴᴛs**", parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == "𝐒ᴛᴀᴛɪsᴛɪᴄs 📊")
def show_stats(message):
    uploaders = len([u for u in users_db if len(users_db[u].get('files', [])) > 0])
    bot.send_message(
        message.chat.id,
        f"📊 **sᴛᴀᴛɪsᴛɪᴄs**\n\n"
        f"👥 ᴛᴏᴛᴀʟ ᴜsᴇʀs: `{len(users_db)}`\n"
        f"📤 ᴜsᴇʀs ᴡɪᴛʜ ᴜᴘʟᴏᴀᴅs: `{uploaders}`\n"
        f"🤖 ʙᴏᴛs ʀᴜɴɴɪɴɢ: `{len(running_processes)}`\n"
        f"⏳ ᴘᴇɴᴅɪɴɢ ᴀᴘᴘʀᴏᴠᴀʟs: `{len(pending_files)}`",
        parse_mode="Markdown"
    )


@bot.message_handler(func=lambda m: m.text == "𝐀ᴅᴍɪɴ 𝐏ᴀɴᴇʟ 👑" and m.from_user.id in (ADMIN_ID, OWNER_ID))
def show_admin_panel(message):
    bot.send_message(message.chat.id, "🎛 **ᴀᴅᴍɪɴ ᴄᴏɴᴛʀᴏʟ ᴄᴇɴᴛᴇʀ**", reply_markup=admin_keyboard(), parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == "𝐂ᴏɴᴛᴀᴄᴛ 𝐎ᴡɴᴇʀ 📞")
def contact(message):
    bot.send_message(message.chat.id, "👤 ᴏᴡɴᴇʀ: `@anandabbu`", parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == "𝐔ᴘᴅᴀᴛᴇs 𝐂ʜᴀɴɴᴇʟ 📢")
def updates(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ", url="https://t.me/+4RHy89hw8-EzNDQ1"))
    bot.send_message(message.chat.id, "📢 ᴋᴇᴇᴘ ᴜᴘᴅᴀᴛᴇᴅ ʜᴇʀᴇ:", reply_markup=markup)


if __name__ == "__main__":
    print("🤖 ⚡ ʀ ʙᴏᴛ ᴘʀᴇᴍɪᴜᴍ ʜᴏsᴛɪɴɢ ʙᴏᴛ ⚡ ᴏɴʟɪɴᴇ...")
    bot.infinity_polling()
