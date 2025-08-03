import json
import logging
import random
import re
import asyncio
from telethon import TelegramClient, events
from telethon.tl.types import PeerUser
from dotenv import load_dotenv
import os
from datetime import datetime

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(filename='/home/alex/Desktop/bots_tg/bot.log', level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Конфигурация из переменных окружения
API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')
PHONE = os.getenv('PHONE')
OWNER_ID = int(os.getenv('OWNER_ID'))

# Проверка, что все переменные окружения загружены
if not all([API_ID, API_HASH, PHONE, OWNER_ID]):
    logging.error("Не все переменные окружения установлены. Проверьте файл .env")
    raise ValueError("Не все переменные окружения установлены. Проверьте файл .env")

# Инициализация клиента Telegram
client = TelegramClient('/home/alex/Desktop/bots_tg/autoresponder_session', API_ID, API_HASH)

# Очистка текста от лишнего
def clean_text(text):
    return re.sub(r'[^\w\s]', '', text).lower().strip() if text else ""

# Загрузка responses.json
def load_responses():
    try:
        with open('/home/alex/Desktop/bots_tg/responses.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logging.warning("Файл responses.json не найден, создается новый")
        default = {
            "что с сервером": [
                "Сервер временно недоступен, мы работаем над этим!",
                "Скоро всё заработает, не переживай!",
                "Проблема известна, скоро исправим 😌"
            ],
            "привет": [
                "Привет! Чем могу помочь?",
                "Здравствуй! 😊",
                "Привет-привет!"
            ],
            "как дела": [
                "Супер!",
                "Работаю!",
                "Потихоньку :)"
            ],
            "спишь": [
                "Ага, бот во сне отвечает 😉",
                "Спать — не в моём протоколе!",
                "Нет, просто медитирую с закрытыми логами...",
                "Бессонница в коде 😴",
                "Нет, я тут. Чем могу помочь?"
            ]
        }
        save_responses(default)
        return default

# Загрузка конфигурации ночного режима
def load_night_config():
    try:
        with open('/home/alex/Desktop/bots_tg/night_config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logging.warning("Файл night_config.json не найден, создается новый")
        default = {"links": {}, "plans": [], "notes": []}
        save_night_config(default)
        return default

# Сохранение responses.json
def save_responses(data):
    with open('/home/alex/Desktop/bots_tg/responses.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# Сохранение night_config.json
def save_night_config(data):
    with open('/home/alex/Desktop/bots_tg/night_config.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# Проверка ночного времени (23:00 - 7:00)
def is_night_time():
    current_hour = datetime.now().hour
    return current_hour >= 23 or current_hour < 7

# Получение информации для ночного сообщения
def get_night_info():
    night_config = load_night_config()
    
    # Список ссылок
    links = night_config.get("links", {})
    links_text = "🔗 Полезные ссылки:\n" + "\n".join(f"- [{name}]({url})" for name, url in links.items()) if links else "🔗 Полезные ссылки не заданы."

    # Планы на завтра
    plans = night_config.get("plans", [])
    plans_text = "📅 Планы на завтра:\n" + "\n".join(f"- {plan}" for plan in plans) if plans else "📅 Планы на завтра не заданы."

    # Заметки/идеи
    notes = night_config.get("notes", [])
    notes_text = "📝 Мои заметки/идеи:\n" + "\n".join(f"- {note}" for note in notes) if notes else "📝 Заметки/идеи не заданы."

    return (
        "Привет, я бот-помощник, пользователь сейчас спит. Возможно, это вам поможет. Просто напишите в чат нужный запрос.\n\n"
        f"{links_text}\n\n{plans_text}\n\n{notes_text}"
    )

# Обработчик входящих сообщений
@client.on(events.NewMessage(incoming=True))
async def handle_message(event):
    # Только личные сообщения
    if not isinstance(event.peer_id, PeerUser):
        return

    # Проверка ночного времени
    if is_night_time():
        await event.reply(get_night_info())
        logging.info(f"Ночной ответ отправлен пользователю {event.sender_id}")
        return

    responses = load_responses()
    user_message_raw = event.raw_text or ""
    message_text = clean_text(user_message_raw)

    # Команда /add
    if user_message_raw.startswith('/add') and event.sender_id == OWNER_ID:
        parts = user_message_raw.split(maxsplit=2)
        if len(parts) < 3:
            await event.reply("Использование: /add <триггер> <ответ>")
            return
        trigger = parts[1].lower().strip()
        response_raw = parts[2]
        response = [r.strip() for r in response_raw.split(',')] if ',' in response_raw else response_raw.strip()
        responses[trigger] = response
        save_responses(responses)
        await event.reply(f"✅ Добавлен триггер: `{trigger}`")
        logging.info(f"Добавлен новый триггер: {trigger}")
        return

    # Команда /remove
    if user_message_raw.startswith('/remove') and event.sender_id == OWNER_ID:
        parts = user_message_raw.split(maxsplit=1)
        if len(parts) < 2:
            await event.reply("Использование: /remove <триггер>")
            return
        trigger = parts[1].lower().strip()
        if trigger in responses:
            del responses[trigger]
            save_responses(responses)
            await event.reply(f"❌ Удалён триггер: `{trigger}`")
            logging.info(f"Удалён триггер: {trigger}")
        else:
            await event.reply(f"Триггер `{trigger}` не найден")
        return

    # Команда /setlinks
    if user_message_raw.startswith('/setlinks') and event.sender_id == OWNER_ID:
        parts = user_message_raw.split(maxsplit=1)
        if len(parts) < 2:
            await event.reply("Использование: /setlinks <название1:ссылка1,название2:ссылка2,...>")
            return
        try:
            links = dict(t.split(':') for t in parts[1].split(',') if ':' in t)
            night_config = load_night_config()
            night_config["links"] = links
            save_night_config(night_config)
            await event.reply(f"✅ Установлены ссылки: {', '.join(f'{name}: {url}' for name, url in links.items())}")
            logging.info(f"Установлены ссылки: {links}")
        except ValueError:
            await event.reply("Ошибка: формат должен быть <название1:ссылка1,название2:ссылка2,...>")
        return

    # Команда /setplans
    if user_message_raw.startswith('/setplans') and event.sender_id == OWNER_ID:
        parts = user_message_raw.split(maxsplit=1)
        if len(parts) < 2:
            await event.reply("Использование: /setplans <план1,план2,...>")
            return
        plans = [p.strip() for p in parts[1].split(',')]
        night_config = load_night_config()
        night_config["plans"] = plans
        save_night_config(night_config)
        await event.reply(f"✅ Установлены планы на завтра: {', '.join(plans)}")
        logging.info(f"Установлены планы на завтра: {plans}")
        return

    # Команда /setnotes
    if user_message_raw.startswith('/setnotes') and event.sender_id == OWNER_ID:
        parts = user_message_raw.split(maxsplit=1)
        if len(parts) < 2:
            await event.reply("Использование: /setnotes <заметка1,заметка2,...>")
            return
        notes = [n.strip() for n in parts[1].split(',')]
        night_config = load_night_config()
        night_config["notes"] = notes
        save_night_config(night_config)
        await event.reply(f"✅ Установлены заметки/идеи: {', '.join(notes)}")
        logging.info(f"Установлены заметки/идеи: {notes}")
        return

    # Проверка на совпадение с шаблонами
    for trigger, reply in responses.items():
        if clean_text(trigger) in message_text:
            await asyncio.sleep(random.uniform(1, 2))  # Имитация живого ответа
            reply_text = random.choice(reply) if isinstance(reply, list) else reply
            await event.reply(reply_text)
            logging.info(f"🗣 Ответ на '{user_message_raw}': {reply_text}")
            return  # Прерываем, чтобы не проверять другие триггеры

# Запуск клиента
async def main():
    if not await client.is_user_authorized():
        logging.info("Запуск авторизации")
        await client.start(phone=PHONE)
    else:
        logging.info("Бот уже авторизован")
    logging.info("🚀 Бот запущен")
    await client.run_until_disconnected()

if __name__ == '__main__':
    with client:
        client.loop.run_until_complete(main())