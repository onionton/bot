import requests
import time
import json
import os

# ===== ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ (настрой на ботхост.ру) =====
TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@bitkoin_1337")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8064799272"))

# Проверка на запуск без переменных
if not TOKEN:
    print("❌ ОШИБКА: Не задан BOT_TOKEN в переменных окружения!")
    print("На ботхост.ру добавь переменную: BOT_TOKEN = твой_токен")
    exit(1)

# ===== ДАННЫЕ =====
msg_counter = 0
banned_users = []
user_anonymous = {}

def load_all_data():
    global msg_counter, banned_users, user_anonymous
    try:
        if os.path.exists("counter.txt"):
            with open("counter.txt", "r") as f:
                msg_counter = int(f.read().strip())
    except:
        msg_counter = 0
    
    try:
        if os.path.exists("banned.txt"):
            with open("banned.txt", "r") as f:
                banned_users = [int(x.strip()) for x in f.read().split(",") if x.strip()]
    except:
        banned_users = []
    
    try:
        if os.path.exists("anon.txt"):
            with open("anon.txt", "r") as f:
                user_anonymous = json.load(f)
    except:
        user_anonymous = {}

def save_all_data():
    with open("counter.txt", "w") as f:
        f.write(str(msg_counter))
    with open("banned.txt", "w") as f:
        f.write(",".join([str(x) for x in banned_users]))
    with open("anon.txt", "w") as f:
        json.dump(user_anonymous, f)

load_all_data()

def send_msg(chat_id, text, kb=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if kb:
        data["reply_markup"] = json.dumps(kb)
    try:
        requests.post(url, json=data, timeout=3)
    except:
        pass

def send_log_to_admin(user_id, username, is_anon, msg_type, preview=""):
    anon_status = "🔒 Анонимно" if is_anon else "👤 Открыто"
    log = f"<b>📨 НОВОЕ СООБЩЕНИЕ</b>\n\n"
    log += f"👤 <b>{username}</b>\n"
    log += f"🆔 <code>{user_id}</code>\n"
    log += f"🎭 Режим: {anon_status}\n"
    log += f"📎 Тип: {msg_type}\n"
    if preview:
        log += f"📝 Превью: <code>{preview[:100]}</code>\n"
    log += f"⏰ {time.strftime('%H:%M:%S %d.%m.%Y')}"
    
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": ADMIN_ID, "text": log, "parse_mode": "HTML"}, timeout=3)
    except:
        pass

def send_to_channel(user_id, text, file_id=None, msg_type="text"):
    global msg_counter
    
    if user_id in banned_users:
        send_msg(user_id, "❌ Вы забанены")
        return False
    
    msg_counter += 1
    save_all_data()
    
    is_anon = user_anonymous.get(str(user_id), False)
    
    username = f"id{user_id}"
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/getChat"
        r = requests.post(url, json={"chat_id": user_id}, timeout=3)
        if r.status_code == 200:
            u = r.json().get("result", {})
            if u.get("username"):
                username = f"@{u['username']}"
            elif u.get("first_name"):
                username = u.get("first_name")
    except:
        pass
    
    send_log_to_admin(user_id, username, is_anon, msg_type, text)
    
    if is_anon:
        header = f"<b>🔸 Аноним</b> | #{msg_counter}"
    else:
        header = f"<b>👤 {username}</b> | #{msg_counter}"
    
    if file_id:
        if msg_type == "photo":
            url = f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
            requests.post(url, json={"chat_id": CHANNEL_ID, "photo": file_id, "caption": header, "parse_mode": "HTML"}, timeout=3)
        elif msg_type == "audio":
            url = f"https://api.telegram.org/bot{TOKEN}/sendAudio"
            requests.post(url, json={"chat_id": CHANNEL_ID, "audio": file_id, "caption": header, "parse_mode": "HTML"}, timeout=3)
        elif msg_type == "document":
            url = f"https://api.telegram.org/bot{TOKEN}/sendDocument"
            requests.post(url, json={"chat_id": CHANNEL_ID, "document": file_id, "caption": header, "parse_mode": "HTML"}, timeout=3)
        elif msg_type == "video":
            url = f"https://api.telegram.org/bot{TOKEN}/sendVideo"
            requests.post(url, json={"chat_id": CHANNEL_ID, "video": file_id, "caption": header, "parse_mode": "HTML"}, timeout=3)
        elif msg_type == "sticker":
            url = f"https://api.telegram.org/bot{TOKEN}/sendSticker"
            requests.post(url, json={"chat_id": CHANNEL_ID, "sticker": file_id}, timeout=3)
            requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", 
                         json={"chat_id": CHANNEL_ID, "text": header, "parse_mode": "HTML"}, timeout=3)
    else:
        full_text = f"{header}\n\n{text}"
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHANNEL_ID, "text": full_text, "parse_mode": "HTML"}, timeout=3)
    
    return True

main_kb = {
    "keyboard": [[{"text": "🔒 Анонимно"}, {"text": "👤 Не анонимно"}]],
    "resize_keyboard": True
}

admin_kb = {
    "inline_keyboard": [
        [{"text": "🚫 Забанить", "callback_data": "ban"}],
        [{"text": "✅ Разбанить", "callback_data": "unban"}],
        [{"text": "📋 Список", "callback_data": "list"}],
        [{"text": "📊 Статистика", "callback_data": "stats"}]
    ]
}

print("🤖 Бот запущен!")
print(f"📢 Канал: {CHANNEL_ID}")
print(f"👨‍💼 Админ: {ADMIN_ID}")
print("-" * 30)

last_id = 0

while True:
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
        r = requests.get(url, params={"offset": last_id + 1, "timeout": 30}, timeout=35)
        
        if r.status_code != 200:
            time.sleep(1)
            continue
        
        updates = r.json().get("result", [])
        
        for upd in updates:
            last_id = upd["update_id"]
            
            if "message" in upd:
                msg = upd["message"]
                chat_id = msg["chat"]["id"]
                user_id = msg["from"]["id"]
                text = msg.get("text", "")
                
                if text == "/start":
                    start_text = """<b>✨ Добро пожаловать!</b>

📨 Я буду отправлять <b>ВСЁ</b>, что ты мне пришлёшь, в канал

📎 Сюда можно отправлять:
• Текст
• Фото
• Видео
• Аудио
• Файлы
• Стикеры

⚙️ Внизу есть кнопки:
<b>🔒 Анонимно</b> — твой ник НЕ будет виден
<b>👤 Не анонимно</b> — твой ник будет виден

💡 Команда <b>/anon</b> или <b>/noanon</b> тоже работает

➡️ Просто напиши мне что-нибудь, и это улетит в канал!"""
                    send_msg(chat_id, start_text, main_kb)
                
                elif text == "/anon":
                    user_anonymous[str(user_id)] = True
                    save_all_data()
                    send_msg(chat_id, "✅ <b>Режим изменён</b>\n\n🔒 Теперь АНОНИМНО", main_kb)
                
                elif text == "/noanon":
                    user_anonymous[str(user_id)] = False
                    save_all_data()
                    send_msg(chat_id, "✅ <b>Режим изменён</b>\n\n👤 Теперь НЕ АНОНИМНО", main_kb)
                
                elif text == "/admin":
                    if user_id == ADMIN_ID:
                        send_msg(chat_id, "<b>🛠 Админ панель</b>", admin_kb)
                    else:
                        send_msg(chat_id, "❌ Доступ запрещён")
                
                elif text == "🔒 Анонимно":
                    user_anonymous[str(user_id)] = True
                    save_all_data()
                    send_msg(chat_id, "✅ Анонимно", main_kb)
                
                elif text == "👤 Не анонимно":
                    user_anonymous[str(user_id)] = False
                    save_all_data()
                    send_msg(chat_id, "✅ Не анонимно", main_kb)
                
                elif text.startswith("/ban "):
                    if user_id == ADMIN_ID:
                        try:
                            uid = int(text.split()[1])
                            if uid not in banned_users:
                                banned_users.append(uid)
                                save_all_data()
                                send_msg(chat_id, f"✅ Забанен {uid}")
                                try:
                                    send_msg(uid, "❌ Вы забанены")
                                except:
                                    pass
                        except:
                            send_msg(chat_id, "❌ /ban ID")
                
                elif text.startswith("/unban "):
                    if user_id == ADMIN_ID:
                        try:
                            uid = int(text.split()[1])
                            if uid in banned_users:
                                banned_users.remove(uid)
                                save_all_data()
                                send_msg(chat_id, f"✅ Разбанен {uid}")
                        except:
                            send_msg(chat_id, "❌ /unban ID")
                
                elif text:
                    if user_id in banned_users:
                        send_msg(chat_id, "❌ Вы забанены")
                    else:
                        send_to_channel(user_id, text)
                        send_msg(chat_id, "✅ Отправлено в канал!", main_kb)
                
                elif msg.get("photo"):
                    if user_id not in banned_users:
                        caption = msg.get("caption", "")
                        send_to_channel(user_id, caption, msg["photo"][-1]["file_id"], "photo")
                        send_msg(chat_id, "✅ Фото отправлено!", main_kb)
                
                elif msg.get("audio"):
                    if user_id not in banned_users:
                        caption = msg.get("caption", "")
                        send_to_channel(user_id, caption, msg["audio"]["file_id"], "audio")
                        send_msg(chat_id, "✅ Аудио отправлено!", main_kb)
                
                elif msg.get("document"):
                    if user_id not in banned_users:
                        caption = msg.get("caption", "")
                        send_to_channel(user_id, caption, msg["document"]["file_id"], "document")
                        send_msg(chat_id, "✅ Файл отправлен!", main_kb)
                
                elif msg.get("video"):
                    if user_id not in banned_users:
                        caption = msg.get("caption", "")
                        send_to_channel(user_id, caption, msg["video"]["file_id"], "video")
                        send_msg(chat_id, "✅ Видео отправлено!", main_kb)
                
                elif msg.get("sticker"):
                    if user_id not in banned_users:
                        send_to_channel(user_id, "", msg["sticker"]["file_id"], "sticker")
                        send_msg(chat_id, "✅ Стикер отправлен!", main_kb)
            
            elif "callback_query" in upd:
                cb = upd["callback_query"]
                user_id = cb["from"]["id"]
                chat_id = cb["message"]["chat"]["id"]
                action = cb["data"]
                
                if user_id != ADMIN_ID:
                    continue
                
                if action == "ban":
                    send_msg(chat_id, "🔨 /ban ID")
                elif action == "unban":
                    send_msg(chat_id, "🔓 /unban ID")
                elif action == "list":
                    if banned_users:
                        users = "\n".join([f"• <code>{uid}</code>" for uid in banned_users])
                        send_msg(chat_id, f"<b>🚫 Забаненные</b>\n\n{users}")
                    else:
                        send_msg(chat_id, "<b>📭 Нет забаненных</b>")
                elif action == "stats":
                    stats = f"<b>📊 Статистика</b>\n\n"
                    stats += f"📨 Сообщений: <b>{msg_counter}</b>\n"
                    stats += f"👥 Пользователей: <b>{len(user_anonymous)}</b>\n"
                    stats += f"🚫 В бане: <b>{len(banned_users)}</b>"
                    send_msg(chat_id, stats)
        
        time.sleep(0.5)
        
    except Exception as e:
        print(f"Ошибка: {e}")
        time.sleep(2)
