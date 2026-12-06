!sudo -u postgres psql -c "DROP DATABASE IF EXISTS universitydb;"

# 1. Установка и запуск PostgreSQL
!sudo apt-get -y -qq update
!sudo apt-get -y -qq install postgresql
!sudo service postgresql start
!sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'BDPASSWORD';"
!sudo -u postgres psql -c "CREATE DATABASE universitydb;"

!gdown --id 1flT-g_bIRPpxUW7Bb8ztqD_Td-wFcA5u -O /content/mydump.sql
!PGPASSWORD='BDPASSWORD' psql -h localhost -U postgres -d universitydb -f /content/mydump.sql

import psycopg2
from psycopg2.extras import DictCursor
conn = psycopg2.connect(host="localhost", database="universitydb", user="postgres", password="BDPASSWORD", port="5432", cursor_factory=DictCursor)
cur = conn.cursor()
cur.execute("SELECT vk_user_id, group_id FROM users;")
for row in cur.fetchall():
    print(f"VK ID: {row['vk_user_id']} | group_id: {row['group_id']}")
cur.close()
conn.close()

import psycopg2
from psycopg2.extras import DictCursor

conn = psycopg2.connect(
    host="localhost", database="universitydb",
    user="postgres", password="BDPASSWORDf", port="5432",
    cursor_factory=DictCursor
)
cur = conn.cursor()

# Смотрим, как хранится vk_id и group_id
cur.execute("SELECT vk_user_id, group_id FROM users;")
for row in cur.fetchall():
    print(f"ID пользователя: {row['vk_user_id']} (тип: {type(row['vk_user_id'])}) | group_id: {row['group_id']}")

cur.close()
conn.close()

# Проверка users
import psycopg2
from psycopg2.extras import DictCursor

conn = psycopg2.connect(
    host="localhost", database="universitydb",
    user="postgres", password="BDPASSWORD", port="5432",
    cursor_factory=DictCursor
)
cur = conn.cursor()

cur.execute("""
    SELECT table_name FROM information_schema.tables
    WHERE table_schema = 'public' ORDER BY table_name;
""")
print("Таблицы:", [r['table_name'] for r in cur.fetchall()])

# Проверим, что users не пустая
cur.execute("SELECT COUNT(*) as cnt FROM users;")
print("Пользователей в users:", cur.fetchone()['cnt'])

cur.close()
conn.close()

# Проверка faculties
import psycopg2
from psycopg2.extras import DictCursor

conn = psycopg2.connect(
    host="localhost", database="universitydb",
    user="postgres", password="BDPASSWORD", port="5432",
    cursor_factory=DictCursor
)
cur = conn.cursor()

# Выводим все факультеты
cur.execute("SELECT * FROM subjects ORDER BY id;")
rows = cur.fetchall()

print(f"Факультетов в таблице: {len(rows)}\n")
for r in rows:
    print(r)

cur.close()
conn.close()

!pip install vk_api

import re
from datetime import datetime, timedelta

import psycopg2
from psycopg2.extras import DictCursor
# ============================================================
# КОНФИГУРАЦИЯ И ПОДКЛЮЧЕНИЕ К POSTGRESQL
# ============================================================

DB_CONFIG = {
    "host": "localhost",
    "database": "universitydb",
    "user": "postgres",
    "password": "BDPASSWORD",
    "port": "5432"
}

def get_db_connection():
    """Универсальный коннектор к СУБД с DictCursor (чтобы обращаться к полям по именам)"""
    return psycopg2.connect(**DB_CONFIG, cursor_factory=DictCursor)


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ СЛУЖЕБНЫЕ ФУНКЦИИ
# ============================================================

def parse_interval_to_minutes(time_str):
    """Переводит строки интервалов типа '2h', '1d', '30m' в целое число минут для БД"""
    match = re.match(r'^(\d+)([mhd])$', time_str.lower().strip())
    if not match:
        return None
    val, unit = int(match.group(1)), match.group(2)
    if unit == 'm': return val          # минуты
    if unit == 'h': return val * 60     # часы
    if unit == 'd': return val * 1440   # дни
    return None


# ============================================================
# БЛОК 1: БАЗОВЫЕ КОМАНДЫ И РЕГИСТРАЦИЯ
# ============================================================

def cmd_start(vk_id):
    """Логика /start — первичная инициализация профиля в users и user_settings"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Используем CAST и str для надежности
    cursor.execute('''
        INSERT INTO users (vk_user_id) VALUES (%s)
        ON CONFLICT (vk_user_id) DO UPDATE SET vk_user_id = EXCLUDED.vk_user_id
        RETURNING id;
    ''', (str(vk_id),))

    user_row = cursor.fetchone()
    user_id = user_row['id']

    cursor.execute('''
        INSERT INTO user_settings (user_id, notifications_enabled, default_remind_interval_minutes, preferred_language)
        VALUES (%s, TRUE, 1440, 'ru')
        ON CONFLICT (user_id) DO NOTHING;
    ''', (user_id,))

    conn.commit()
    cursor.close()
    conn.close()

    return ("👋 Привет! Я университетский бот-планировщик дедлайнов.\n\n"
            "Чтобы начать, укажите вашу группу. Отправьте команду:\n"
            "/group <Факультет> <Группа> (например: /group Информатики ИВТ-21)")


def cmd_help():
    """Логика /help — возвращает текстовый справочник по командам"""
    return (
        "📖 Справочник команд бота:\n\n"
        "🗂️ Дедлайны:\n"
        "🔹 /add <предмет> <дата> <название> — создать дедлайн (Дата: ГГГГ-ММ-ДД)\n"
        "🔹 /list — все ваши активные дедлайны\n"
        "🔹 /list <предмет> — дедлайны по конкретному предмету\n"
        "🔹 /done <id> — отметить выполненным\n"
        "🔹 /cancel <id> — отменить дедлайн\n"
        "🔹 /edit <id> <title|description|date> <новое_значение> — изменить поля дедлайна\n"
        "🔹 /soon — дедлайны на неделю вперёд\n"
        "🔹 /overdue — список просроченных задач\n\n"
        "⏰ Напоминания (Будильники):\n"
        "🔹 /remind <id_дедлайна> <время> — добавить напоминание (пример: 2h, 1d)\n"
        "🔹 /reminds <id_дедлайна> — список напоминаний к дедлайну\n"
        "🔹 /unremind <id_напоминания> — удалить будильник\n\n"
        "📚 Предметы и Преподаватели:\n"
        "🔹 /subjects — список предметов вашей группы\n"
        "🔹 /add_subject <название> [код] [ФИО_преподавателя] — добавить новый предмет\n"
        "🔹 /teachers — список преподавателей\n\n"
        "⚙️ Настройки:\n"
        "🔹 /settings — ваши текущие настройки\n"
        "🔹 /notify on|off — включить/выключить уведомления\n"
        "🔹 /interval <время> — изменить стандартный таймер напоминаний (например, 12h)\n"
        "🔹 /timezone <зона> — установить часовой пояс (например, Asia/Tomsk)\n"
        "🔹 /group <факультет> <группа> — сменить вашу учебную группу"
    )


# ============================================================
# БЛОК 2: УПРАВЛЕНИЕ ДЕДЛАЙНАМИ
# ============================================================

def cmd_add_deadline(vk_id, subject_code, date_str, title):
    """Логика /add — валидирует данные, ищет предмет группы и создает дедлайн с напоминанием"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Ищем пользователя (SELECT, а не UPDATE!)
    cursor.execute("SELECT id, group_id FROM users WHERE CAST(vk_user_id AS TEXT) = %s;", (str(vk_id),))
    user = cursor.fetchone()
    if not user or not user['group_id']:
        cursor.close()
        conn.close()
        return "⚠️ Ошибка: Сначала привяжите вашу группу с помощью команды /group"

    # Ищем предмет по коду
    cursor.execute("SELECT id FROM subjects WHERE UPPER(code) = %s;", (subject_code.upper(),))
    subj = cursor.fetchone()
    if not subj:
        cursor.close()
        conn.close()
        return f"❌ Предмет с кодом '{subject_code}' не найден. Создайте его через /add_subject."

    try:
        deadline_dt = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        cursor.close()
        conn.close()
        return "⚠️ Ошибка формата даты! Пишите в формате ГГГГ-ММ-ДД (например: 2026-12-15)"

    # Записываем дедлайн в таблицу deadlines
    cursor.execute('''
        INSERT INTO deadlines (user_id, subject_id, title, deadline_at, status)
        VALUES (%s, %s, %s, %s, 'active') RETURNING id;
    ''', (user['id'], subj['id'], title, deadline_dt))
    deadline_id = cursor.fetchone()['id']

    # Подтягиваем персональный интервал напоминаний
    cursor.execute("SELECT default_remind_interval_minutes FROM user_settings WHERE user_id = %s;", (user['id'],))
    sett = cursor.fetchone()
    interval = sett['default_remind_interval_minutes'] if sett else 1440

    # Ставим будильник
    cursor.execute('''
        INSERT INTO reminders (deadline_id, minutes_before, sent)
        VALUES (%s, %s, FALSE);
    ''', (deadline_id, interval))

    conn.commit()
    cursor.close()
    conn.close()
    return f"✅ Дедлайн ID: {deadline_id} '{title}' сохранен! Создано напоминание за {interval} мин."


def cmd_list_deadlines(vk_id, subject_code=None):
    """Логика /list и /list <предмет>"""
    conn = get_db_connection()
    cursor = conn.cursor()

    query = '''
        SELECT d.id, s.code, d.title, d.deadline_at
        FROM deadlines d
        JOIN users u ON d.user_id = u.id
        JOIN subjects s ON d.subject_id = s.id
        WHERE CAST(u.vk_user_id AS TEXT) = %s AND d.status = 'active'
    '''
    params = [str(vk_id)]

    if subject_code:
        query += " AND UPPER(s.code) = %s"
        params.append(subject_code.upper())

    query += " ORDER BY d.deadline_at ASC;"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    if not rows:
        return "🎉 У вас нет активных дедлайнов по этому запросу!"

    res = "📅 Ваши активные дедлайны:\n"
    for r in rows:
        res += f"• ID: {r['id']} | [{r['code']}] {r['title']} — до {r['deadline_at'].strftime('%d.%m.%Y')}\n"
    return res


def cmd_change_status(vk_id, deadline_id, status):
    """Логика /done и /cancel"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT d.id FROM deadlines d
        JOIN users u ON d.user_id = u.id
        WHERE d.id = %s AND CAST(u.vk_user_id AS TEXT) = %s;
    ''', (deadline_id, str(vk_id)))

    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return "❌ Дедлайн с таким ID не найден в вашем профиле."

    now = datetime.now()
    if status == 'completed':
        cursor.execute("UPDATE deadlines SET status='completed', completed_at=%s WHERE id=%s;",
                       (now, deadline_id))
        msg = f"✅ Задача ID {deadline_id} переведена в статус 'Выполнено'!"
    else:
        cursor.execute("UPDATE deadlines SET status='cancelled', cancelled_at=%s WHERE id=%s;",
                       (now, deadline_id))
        msg = f"❌ Задача ID {deadline_id} отменена."

    conn.commit()
    cursor.close()
    conn.close()
    return msg


def cmd_edit_deadline(vk_id, deadline_id, field, new_value):
    """Логика /edit"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT d.id FROM deadlines d JOIN users u ON d.user_id = u.id "
        "WHERE d.id = %s AND CAST(u.vk_user_id AS TEXT) = %s;",
        (deadline_id, str(vk_id))
    )
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return "❌ Дедлайн не найден."

    if field == 'date':
        try:
            new_value = datetime.strptime(new_value, "%Y-%m-%d")
            field = 'deadline_at'
        except ValueError:
            cursor.close()
            conn.close()
            return "⚠️ Неверный формат даты! Нужен ГГГГ-ММ-ДД"
    elif field not in ['title', 'description']:
        cursor.close()
        conn.close()
        return "⚠️ Редактировать можно только поля: title, description, date"

    cursor.execute(f"UPDATE deadlines SET {field} = %s WHERE id = %s;", (new_value, deadline_id))
    conn.commit()
    cursor.close()
    conn.close()
    return f"📝 Дедлайн ID {deadline_id} обновлен. Поле '{field}' успешно изменено."


def cmd_soon_or_overdue(vk_id, mode='soon'):
    """Логика /soon и /overdue"""
    conn = get_db_connection()
    cursor = conn.cursor()

    now = datetime.now()
    if mode == 'soon':
        query = '''
            SELECT d.id, s.code, d.title, d.deadline_at FROM deadlines d
            JOIN users u ON d.user_id = u.id JOIN subjects s ON d.subject_id = s.id
            WHERE CAST(u.vk_user_id AS TEXT) = %s AND d.status = 'active' AND d.deadline_at BETWEEN %s AND %s
            ORDER BY d.deadline_at ASC;
        '''
        params = (str(vk_id), now, now + timedelta(days=7))
        title_msg = "⏳ Дедлайны на ближайшие 7 дней:\n"
    else:
        query = '''
            SELECT d.id, s.code, d.title, d.deadline_at FROM deadlines d
            JOIN users u ON d.user_id = u.id JOIN subjects s ON d.subject_id = s.id
            WHERE CAST(u.vk_user_id AS TEXT) = %s AND d.status = 'active' AND d.deadline_at < %s
            ORDER BY d.deadline_at DESC;
        '''
        params = (str(vk_id), now)
        title_msg = "🚨 Хвосты! Просроченные дедлайны:\n"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    if not rows:
        return "🎉 Чисто! По этому фильтру задач не обнаружено."

    res = title_msg
    for r in rows:
        res += f"• ID: {r['id']} | [{r['code']}] {r['title']} — Срок: {r['deadline_at'].strftime('%d.%m.%Y')}\n"
    return res


# ============================================================
# БЛОК 3: ПЛАН НАПОМИНАНИЙ (БУДИЛЬНИКИ)
# ============================================================

def cmd_add_remind(vk_id, deadline_id, time_str):
    """Логика /remind"""
    minutes = parse_interval_to_minutes(time_str)
    if not minutes:
        return "⚠️ Неверный формат времени. Пишите, например: 45m, 3h, 2d"

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT d.id FROM deadlines d JOIN users u ON d.user_id = u.id "
        "WHERE d.id = %s AND CAST(u.vk_user_id AS TEXT) = %s;",
        (deadline_id, str(vk_id))
    )
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return "❌ Дедлайн не найден в вашей базе."

    try:
        cursor.execute('''
            INSERT INTO reminders (deadline_id, minutes_before, sent)
            VALUES (%s, %s, FALSE);
        ''', (deadline_id, minutes))
        conn.commit()
        msg = f"🔔 Будильник заведен! Напомню за {time_str} до дедлайна."
    except psycopg2.IntegrityError:
        conn.rollback()
        msg = "⚠️ Такое напоминание для этой задачи уже есть в графике."

    cursor.close()
    conn.close()
    return msg


def cmd_list_reminds(vk_id, deadline_id):
    """Логика /reminds"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT r.id, r.minutes_before, r.sent
        FROM reminders r
        JOIN deadlines d ON r.deadline_id = d.id
        JOIN users u ON d.user_id = u.id
        WHERE d.id = %s AND CAST(u.vk_user_id AS TEXT) = %s
        ORDER BY r.minutes_before ASC;
    ''', (deadline_id, str(vk_id)))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    if not rows:
        return "🔔 Напоминаний для этого дедлайна пока не создано."

    res = f"🎛️ График напоминаний для дедлайна ID {deadline_id}:\n"
    for r in rows:
        status = "Отправлено" if r['sent'] else "В очереди"
        res += f"• Таймер ID: {r['id']} | За {r['minutes_before']} мин. ({status})\n"
    return res


def cmd_unremind(vk_id, remind_id):
    """Логика /unremind"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT r.id FROM reminders r
        JOIN deadlines d ON r.deadline_id = d.id
        JOIN users u ON d.user_id = u.id
        WHERE r.id = %s AND CAST(u.vk_user_id AS TEXT) = %s;
    ''', (remind_id, str(vk_id)))
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return "❌ Такое напоминание не найдено."

    cursor.execute("DELETE FROM reminders WHERE id = %s;", (remind_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return f"🗑️ Напоминание ID {remind_id} удалено из планировщика."


# ============================================================
# БЛОК 4: СПРАВОЧНИКИ ПРЕДМЕТОВ И ПРЕПОДАВАТЕЛЕЙ
# ============================================================

def cmd_add_subject(vk_id, name, code=None, teacher_name=None):
    """Логика /add_subject"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # ИСПРАВЛЕНО: здесь тоже должен быть SELECT, а не UPDATE!
    cursor.execute("SELECT group_id FROM users WHERE CAST(vk_user_id AS TEXT) = %s;", (str(vk_id),))
    user = cursor.fetchone()
    if not user or not user['group_id']:
        cursor.close()
        conn.close()
        return "⚠️ Сначала привяжите профиль к группе через /group."

    teacher_id = None
    if teacher_name:
        cursor.execute("SELECT id FROM teachers WHERE LOWER(full_name) = %s;", (teacher_name.lower(),))
        t_row = cursor.fetchone()
        if t_row:
            teacher_id = t_row['id']
        else:
            cursor.execute("INSERT INTO teachers (full_name) VALUES (%s) RETURNING id;", (teacher_name,))
            teacher_id = cursor.fetchone()['id']

    if not code:
        code = "".join([word for word in name.split()]).upper()

    try:
        cursor.execute('''
            INSERT INTO subjects (name, code, teacher_id)
            VALUES (%s, %s, %s);
        ''', (name, code.upper(), teacher_id))
        conn.commit()
        msg = f"📚 Предмет '{name}' [{code.upper()}] успешно добавлен!"
    except psycopg2.IntegrityError:
        conn.rollback()
        msg = f"⚠️ Предмет с кодом '{code.upper()}' уже существует."

    cursor.close()
    conn.close()
    return msg


def cmd_list_subjects(vk_id):
    """Логика /subjects"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT s.name, s.code
        FROM subjects s
        JOIN group_subjects gs ON s.id = gs.subject_id
        JOIN users u ON gs.group_id = u.group_id
        WHERE CAST(u.vk_user_id AS TEXT) = %s
        ORDER BY s.code::int;
    ''', (str(vk_id),))

    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    if not rows:
        return "📚 У вашей группы пока нет созданных предметов."

    res = "📖 Список предметов вашей группы:\n"
    for r in rows:
        res += f"• [{r['code']}] {r['name']}\n"
    return res


# ============================================================
# БЛОК 5: ЛИЧНЫЕ НАСТРОЙКИ ПОЛЬЗОВАТЕЛЯ
# ============================================================

def cmd_group(vk_id, faculty_name, group_name):
    """Логика /group"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM faculties WHERE LOWER(name) = %s;", (faculty_name.lower(),))
    fac_row = cursor.fetchone()
    if fac_row:
        faculty_id = fac_row['id']
    else:
        cursor.execute("INSERT INTO faculties (name) VALUES (%s) RETURNING id;", (faculty_name,))
        faculty_id = cursor.fetchone()['id']

    cursor.execute("SELECT id FROM groups WHERE LOWER(name) = %s AND faculty_id = %s;",
                   (group_name.lower(), faculty_id))
    group_row = cursor.fetchone()
    if group_row:
        group_id = group_row['id']
    else:
        cursor.execute("INSERT INTO groups (faculty_id, name) VALUES (%s, %s) RETURNING id;",
                       (faculty_id, group_name))
        group_id = cursor.fetchone()['id']

    # Обновляем привязку (с CAST)
    cursor.execute("UPDATE users SET group_id = %s WHERE CAST(vk_user_id AS TEXT) = %s;", (group_id, str(vk_id)))

    conn.commit()
    cursor.close()
    conn.close()
    return f"✅ Факультет '{faculty_name}' и группа '{group_name}' успешно сохранены в вашем профиле!"

def cmd_set_settings(vk_id, setting_type, value):
    """Универсальная логика апдейта параметров"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Убрано u., добавлен CAST
    cursor.execute("SELECT id FROM users WHERE CAST(vk_user_id AS TEXT) = %s;", (str(vk_id),))
    user_row = cursor.fetchone()
    if not user_row:
        cursor.close()
        conn.close()
        return "❌ Пользователь не найден. Сначала отправьте /start."
    user_id = user_row['id']

    if setting_type == 'notify':
        val = True if value.lower() == 'on' else False
        cursor.execute("UPDATE user_settings SET notifications_enabled = %s WHERE user_id = %s;",
                       (val, user_id))
        msg = f"🔔 Режим 'Не беспокоить': уведомления {'ВКЛЮЧЕНЫ' if val else 'ВЫКЛЮЧЕНЫ'}."
    elif setting_type == 'interval':
        minutes = parse_interval_to_minutes(value)
        if not minutes:
            cursor.close()
            conn.close()
            return "⚠️ Ошибка формата интервала. Пример: 12h, 1d, 30m"
        cursor.execute("UPDATE user_settings SET default_remind_interval_minutes = %s WHERE user_id = %s;",
                       (minutes, user_id))
        msg = f"⏱️ Стандартное время напоминаний обновлено: {value} ({minutes} мин.)"
    elif setting_type == 'timezone':
        # Примечание: в вашей базе нет колонки timezone, этот код может упасть, если вы её не добавили!
        cursor.execute("UPDATE user_settings SET timezone = %s WHERE user_id = %s;",
                       (value, user_id))
        msg = f"🌍 Часовой пояс сохранен: {value}"
    else:
        cursor.close()
        conn.close()
        return "⚠️ Неизвестный тип настройки."

    conn.commit()
    cursor.close()
    conn.close()
    return msg

import json
import os
from datetime import datetime, timedelta
from google.colab import userdata


import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor as C
from vk_api.utils import get_random_id

# Если бэкенд в отдельном файле backend.py:
# from backend import *
# В Colab просто сначала запустите ячейку с бэкендом.

# ============================================================
# НАСТРОЙКИ
# ============================================================
# В Colab: os.environ["VK_TOKEN"] = "новый_токен"  (в отдельной ячейке, не храните в коде)
os.environ["VK_TOKEN"] = userdata.get("VK_TOKEN")
VK_TOKEN = os.environ["VK_TOKEN"]
GROUP_ID = 242944173

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, group_id=GROUP_ID)

states = {}    # vk_id -> {"step": ..., ...}  (пошаговый ввод текста)
known = set()  # кто уже зарегистрирован в этом запуске


# ============================================================
# КЛАВИАТУРЫ
# ============================================================
def btn(label, color=C.SECONDARY, **payload):
    return (label[:40], color, payload)


def build(rows):
    kb = VkKeyboard(one_time=False)
    for i, row in enumerate(rows):
        if i:
            kb.add_line()
        for label, color, payload in row:
            kb.add_button(label, color=color, payload=payload)
    return kb.get_keyboard()


MENU_BTN = btn("🏠 Меню", C.PRIMARY, a="menu")

MENU = [
    [btn("📅 Мои дедлайны", C.PRIMARY, a="list"), btn("➕ Добавить", C.POSITIVE, a="add")],
    [btn("⏳ Скоро", a="soon"), btn("🚨 Просроченные", C.NEGATIVE, a="overdue")],
    [btn("📚 Предметы", a="subjects"), btn("⚙️ Настройки", a="settings")],
    [btn("📖 Помощь", a="help")],
]


def send(uid, text, rows=None):
    vk.messages.send(
        user_id=uid, message=text, random_id=get_random_id(),
        keyboard=build(rows if rows is not None else MENU),
    )


def pairs(buttons, per_row=2):
    return [buttons[i:i + per_row] for i in range(0, len(buttons), per_row)]


# ============================================================
# ДОП. ЗАПРОСЫ К БД (для построения кнопок)
# ============================================================
def db_deadlines(vk_id, limit=8):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        SELECT d.id, s.code, d.title FROM deadlines d
        JOIN users u ON d.user_id = u.id
        JOIN subjects s ON d.subject_id = s.id
        WHERE CAST(u.vk_user_id AS TEXT) = %s AND d.status = 'active'
        ORDER BY d.deadline_at ASC LIMIT %s;
    ''', (str(vk_id), limit))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def db_subjects(vk_id, limit=20):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        SELECT s.code, s.name FROM subjects s
        JOIN group_subjects gs ON s.id = gs.subject_id
        JOIN users u ON gs.group_id = u.group_id
        WHERE CAST(u.vk_user_id AS TEXT) = %s
        ORDER BY s.code::int LIMIT %s;
    ''', (str(vk_id), limit))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def db_reminders(vk_id, deadline_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        SELECT r.id, r.minutes_before FROM reminders r
        JOIN deadlines d ON r.deadline_id = d.id
        JOIN users u ON d.user_id = u.id
        WHERE d.id = %s AND CAST(u.vk_user_id AS TEXT) = %s
        ORDER BY r.minutes_before;
    ''', (deadline_id, str(vk_id)))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


# ============================================================
# ЭКРАНЫ
# ============================================================
HELP_TEXT = (
    "📖 Как пользоваться ботом:\n\n"
    "📅 Мои дедлайны — список; нажмите на дедлайн, чтобы отметить выполненным, "
    "отменить, изменить или настроить напоминания.\n"
    "➕ Добавить — выберите предмет, дату и введите название.\n"
    "⏳ Скоро / 🚨 Просроченные — ближайшие 7 дней и хвосты.\n"
    "📚 Предметы — предметы группы и добавление нового.\n"
    "⚙️ Настройки — уведомления, интервал напоминаний, часовой пояс, группа.\n\n"
    "Если бот ждёт от вас текст, просто напишите его. Кнопка «Меню» отменяет ввод."
)


def screen_deadline(uid, did):
    send(uid, f"Дедлайн ID {did}. Что сделать?", [
        [btn("✅ Выполнено", C.POSITIVE, a="done", id=did),
         btn("❌ Отменить", C.NEGATIVE, a="cancel", id=did)],
        [btn("✏️ Изменить", a="edit", id=did),
         btn("⏰ Напоминания", a="reminds", id=did)],
        [btn("⬅️ К списку", a="list"), MENU_BTN],
    ])


def screen_reminds(uid, did):
    text = cmd_list_reminds(uid, did)
    rows = [[btn(f"🗑 #{r['id']} (за {r['minutes_before']} мин)", C.NEGATIVE, a="unrem", id=r["id"], d=did)]
            for r in db_reminders(uid, did)[:6]]
    rows.append([btn("➕ Добавить", C.POSITIVE, a="addrem", id=did)])
    rows.append([btn("⬅️ Назад", a="dl", id=did), MENU_BTN])
    send(uid, text, rows)


def screen_settings(uid):
    send(uid, "⚙️ Настройки:", [
        [btn("🔔 Уведомления: вкл", C.POSITIVE, a="notify", v="on"),
         btn("🔕 Уведомления: выкл", C.NEGATIVE, a="notify", v="off")],
        [btn("⏱ Интервал напоминаний", a="interval"), btn("🌍 Часовой пояс", a="tz")],
        [btn("🎓 Сменить группу", a="group")],
        [MENU_BTN],
    ])


# ============================================================
# ОБРАБОТКА НАЖАТИЙ КНОПОК
# ============================================================
FLOW_ACTIONS = {"date", "skip"}  # эти действия продолжают начатый диалог


def handle_payload(uid, p):
    a = p.get("a")
    if a not in FLOW_ACTIONS:
        states.pop(uid, None)

    if a == "menu":
        send(uid, "Главное меню:")

    elif a == "help":
        send(uid, HELP_TEXT)

    # ---- дедлайны ----
    elif a == "list":
        rows = db_deadlines(uid)
        text = cmd_list_deadlines(uid)
        kb_rows = pairs([btn(f"ID{r['id']} {r['title']}"[:40], a="dl", id=r["id"]) for r in rows])
        kb_rows.append([MENU_BTN])
        send(uid, text + ("\nНажмите на дедлайн для действий 👇" if rows else ""), kb_rows)

    elif a == "dl":
        screen_deadline(uid, p["id"])

    elif a == "done":
        send(uid, cmd_change_status(uid, p["id"], "completed"))

    elif a == "cancel":
        send(uid, cmd_change_status(uid, p["id"], "cancelled"))

    elif a == "soon":
        send(uid, cmd_soon_or_overdue(uid, "soon"))

    elif a == "overdue":
        send(uid, cmd_soon_or_overdue(uid, "overdue"))

    elif a == "edit":
        did = p["id"]
        send(uid, "Что изменить?", [
            [btn("Название", a="editf", id=did, f="title"),
             btn("Описание", a="editf", id=did, f="description")],
            [btn("Дату", a="editf", id=did, f="date")],
            [btn("⬅️ Назад", a="dl", id=did), MENU_BTN],
        ])

    elif a == "editf":
        states[uid] = {"step": "edit_value", "id": p["id"], "field": p["f"]}
        hint = " (формат ГГГГ-ММ-ДД)" if p["f"] == "date" else ""
        send(uid, f"Введите новое значение{hint}:", [[MENU_BTN]])

    # ---- добавление дедлайна ----
    elif a == "add":
        subs = db_subjects(uid)
        if not subs:
            send(uid, "📚 У вашей группы пока нет предметов. Сначала добавьте предмет "
                      "(и убедитесь, что указана группа).",
                 [[btn("➕ Добавить предмет", C.POSITIVE, a="addsubj")],
                  [btn("🎓 Указать группу", a="group")], [MENU_BTN]])
        else:
            kb_rows = pairs([btn(f"{s['name']}"[:40], a="subj", c=s["code"]) for s in subs])
            kb_rows.append([MENU_BTN])
            send(uid, "Выберите предмет:", kb_rows)

    elif a == "subj":
        states[uid] = {"step": "add_date", "code": p["c"]}
        today = datetime.now().date()
        opts = [("Завтра", 1), ("Через 3 дня", 3), ("Через неделю", 7), ("Через 2 недели", 14)]
        kb_rows = pairs([btn(l, a="date", v=(today + timedelta(days=d)).isoformat()) for l, d in opts])
        kb_rows.append([MENU_BTN])
        send(uid, "Выберите срок кнопкой или напишите дату в формате ГГГГ-ММ-ДД:", kb_rows)

    elif a == "date":
        st = states.get(uid)
        if not st or st.get("step") != "add_date":
            send(uid, "Сначала выберите предмет.", [[btn("➕ Добавить", a="add")], [MENU_BTN]])
        else:
            st.update(step="add_title", date=p["v"])
            send(uid, f"Срок: {p['v']}. Теперь напишите название дедлайна:", [[MENU_BTN]])

    # ---- напоминания ----
    elif a == "reminds":
        screen_reminds(uid, p["id"])

    elif a == "addrem":
        did = p["id"]
        opts = [("1 час", "1h"), ("3 часа", "3h"), ("1 день", "1d"), ("2 дня", "2d")]
        kb_rows = pairs([btn(l, a="remq", id=did, v=v) for l, v in opts])
        kb_rows.append([btn("✍️ Своё время", a="remc", id=did)])
        kb_rows.append([btn("⬅️ Назад", a="reminds", id=did)])
        send(uid, "За сколько напомнить?", kb_rows)

    elif a == "remq":
        res = cmd_add_remind(uid, p["id"], p["v"])
        send(uid, res, [[btn("⏰ К напоминаниям", a="reminds", id=p["id"])], [MENU_BTN]])

    elif a == "remc":
        states[uid] = {"step": "remind_custom", "id": p["id"]}
        send(uid, "Напишите время, например: 45m, 3h, 2d", [[MENU_BTN]])

    elif a == "unrem":
        res = cmd_unremind(uid, p["id"])
        send(uid, res, [[btn("⏰ К напоминаниям", a="reminds", id=p["d"])], [MENU_BTN]])

    # ---- предметы ----
    elif a == "subjects":
        send(uid, cmd_list_subjects(uid),
             [[btn("➕ Добавить предмет", C.POSITIVE, a="addsubj")], [MENU_BTN]])

    elif a == "addsubj":
        states[uid] = {"step": "subj_name"}
        send(uid, "Напишите название предмета:", [[MENU_BTN]])

    elif a == "skip":
        st = states.get(uid)
        if st and st["step"] == "subj_code":
            st.update(step="subj_teacher", code=None)
            send(uid, "Напишите ФИО преподавателя или пропустите:",
                 [[btn("Пропустить", a="skip")], [MENU_BTN]])
        elif st and st["step"] == "subj_teacher":
            states.pop(uid)
            send(uid, cmd_add_subject(uid, st["name"], st.get("code"), None))

    # ---- настройки ----
    elif a == "settings":
        screen_settings(uid)

    elif a == "notify":
        send(uid, cmd_set_settings(uid, "notify", p["v"]), [[btn("⚙️ Настройки", a="settings")], [MENU_BTN]])

    elif a == "interval":
        opts = [("1 час", "1h"), ("6 часов", "6h"), ("12 часов", "12h"), ("1 день", "1d"), ("2 дня", "2d")]
        kb_rows = pairs([btn(l, a="intq", v=v) for l, v in opts], 3)
        kb_rows.append([btn("✍️ Своё значение", a="intc")])
        kb_rows.append([btn("⬅️ Назад", a="settings")])
        send(uid, "Стандартный интервал напоминаний для новых дедлайнов:", kb_rows)

    elif a == "intq":
        send(uid, cmd_set_settings(uid, "interval", p["v"]), [[btn("⚙️ Настройки", a="settings")], [MENU_BTN]])

    elif a == "intc":
        states[uid] = {"step": "interval_custom"}
        send(uid, "Напишите интервал, например: 12h, 1d, 30m", [[MENU_BTN]])

    elif a == "tz":
        states[uid] = {"step": "timezone"}
        send(uid, "Напишите часовой пояс, например: Asia/Tomsk", [[MENU_BTN]])

    elif a == "group":
        states[uid] = {"step": "group_fac"}
        send(uid, "Напишите название факультета (например: Информатики):", [[MENU_BTN]])

    else:
        send(uid, "Главное меню:")


# ============================================================
# ОБРАБОТКА ТЕКСТА (когда бот ждёт ввод)
# ============================================================
def handle_state(uid, text):
    st = states[uid]
    step = st["step"]

    if step == "add_date":
        try:
            datetime.strptime(text, "%Y-%m-%d")
        except ValueError:
            send(uid, "⚠️ Неверный формат. Нужен ГГГГ-ММ-ДД, например 2026-12-15:", [[MENU_BTN]])
            return
        st.update(step="add_title", date=text)
        send(uid, "Теперь напишите название дедлайна:", [[MENU_BTN]])

    elif step == "add_title":
        states.pop(uid)
        send(uid, cmd_add_deadline(uid, st["code"], st["date"], text))

    elif step == "edit_value":
        states.pop(uid)
        send(uid, cmd_edit_deadline(uid, st["id"], st["field"], text),
             [[btn("⬅️ К дедлайну", a="dl", id=st["id"])], [MENU_BTN]])

    elif step == "remind_custom":
        states.pop(uid)
        send(uid, cmd_add_remind(uid, st["id"], text),
             [[btn("⏰ К напоминаниям", a="reminds", id=st["id"])], [MENU_BTN]])

    elif step == "subj_name":
        st.update(step="subj_code", name=text)
        send(uid, "Напишите код предмета (например: MATH) или пропустите:",
             [[btn("Пропустить", a="skip")], [MENU_BTN]])

    elif step == "subj_code":
        st.update(step="subj_teacher", code=text)
        send(uid, "Напишите ФИО преподавателя или пропустите:",
             [[btn("Пропустить", a="skip")], [MENU_BTN]])

    elif step == "subj_teacher":
        states.pop(uid)
        send(uid, cmd_add_subject(uid, st["name"], st.get("code"), text))

    elif step == "interval_custom":
        states.pop(uid)
        send(uid, cmd_set_settings(uid, "interval", text))

    elif step == "timezone":
        states.pop(uid)
        try:
            res = cmd_set_settings(uid, "timezone", text)
        except Exception:
            res = "⚠️ Не удалось сохранить часовой пояс (в user_settings нет колонки timezone)."
        send(uid, res)

    elif step == "group_fac":
        st.update(step="group_name", fac=text)
        send(uid, "Теперь напишите название группы (например: ИВТ-21):", [[MENU_BTN]])

    elif step == "group_name":
        states.pop(uid)
        send(uid, cmd_group(uid, st["fac"], text))


# ============================================================
# ГЛАВНЫЙ ЦИКЛ
# ============================================================
print("🚀 Бот с кнопками запущен!")

for event in longpoll.listen():
    if event.type != VkBotEventType.MESSAGE_NEW:
        continue

    msg = event.message
    uid = msg.from_id
    text = (msg.text or "").strip()
    raw_payload = msg.get("payload")
    payload = json.loads(raw_payload) if raw_payload else None

    try:
        # регистрация пользователя при первом контакте
        if uid not in known:
            cmd_start(uid)
            known.add(uid)
            if not payload:
                send(uid, "👋 Привет! Я бот-планировщик дедлайнов.\n"
                          "Для начала укажите вашу учебную группу 👇",
                     [[btn("🎓 Указать группу", C.POSITIVE, a="group")], [MENU_BTN]])
                continue

        if payload:
            handle_payload(uid, payload)
        elif uid in states:
            handle_state(uid, text)
        else:
            send(uid, "Выберите действие на кнопках 👇")

    except Exception as e:
        states.pop(uid, None)
        print(f"Ошибка: {e}")
        send(uid, "⚠️ Что-то пошло не так. Попробуйте ещё раз.")