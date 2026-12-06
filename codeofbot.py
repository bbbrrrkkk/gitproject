# 1. Установка и запуск PostgreSQL
!sudo apt-get -y -qq update
!sudo apt-get -y -qq install postgresql
!sudo service postgresql start
!sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'BDPASSWORD';"
!sudo -u postgres psql -c "CREATE DATABASE universitydb;"

!gdown --id E<8Ti(Z*If7#6y<<A?UTZR.7f07$BMuMF -O /content/my_dump2.sql
!PGPASSWORD='BDPASSWORD' psql -h localhost -U postgres -d universitydb -f /content/my_dump2.sql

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
    user="postgres", password="BDPASSWORD", port="5432",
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
cur.execute("SELECT * FROM faculties ORDER BY id;")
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
        ORDER BY s.name;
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

import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType

# ============================================================
# НАСТРОЙКИ ВК
# ============================================================
VK_TOKEN = "gYu]>;!}*hN\vT6%PnpcsECsRo)P(NaeI<3CmG*Ief(>!Z.2ZZ1uOp%F+,B@gG{YgYu]>;!}*hN\vT6%PnpcsECsRo)P(NaeI<3CmG*Ief(>!Z.2ZZ1uOp%F+,B@gG{YgYu]>;!}*hN\vT6%PnpcsECsRo)P(NaeI<3CmG*Ief(>!Z.2ZZ1uOp%F+,B@gG{Y"
GROUP_ID = 242944173  # Настоящий цифровой ID вашей группы

try:
    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()
    longpoll = VkBotLongPoll(vk_session, group_id=GROUP_ID)
    print("🚀 Финальная сборка бота запущена. Все системы бэкенда активны!")
except Exception as e:
    print(f"🛑 Ошибка инициализации ВК: {e}")

# Бесконечный цикл прослушивания событий
for event in longpoll.listen():
    if event.type == VkBotEventType.MESSAGE_NEW:
        text = event.message.text.strip()
        vk_id = event.message.from_id

        # Разбиваем строку на аргументы
        args = text.split()
        if not args:
            continue

        # Выделяем саму команду (первое слово) в нижнем регистре
        command = args[0].lower()

        # Переменная для ответа бэкенда
        res = ""

        # 1. БАЗОВЫЕ КОМАНДЫ
        if command == "/start":
            res = cmd_start(vk_id)
        elif command == "/help":
            res = cmd_help()

        # 2. НАСТРОЙКИ И ГРУППЫ
        elif command == "/group":
            if len(args) < 3:
                res = "⚠️ Формат: /group <Факультет> <Группа>"
            else:
                res = cmd_group(vk_id, args[1], args[2])
        elif command == "/notify":
            if len(args) < 2:
                res = "⚠️ Формат: /notify on или /notify off"
            else:
                res = cmd_set_settings(vk_id, 'notify', args[1])
        elif command == "/interval":
            if len(args) < 2:
                res = "⚠️ Формат: /interval 2h или /interval 1d"
            else:
                res = cmd_set_settings(vk_id, 'interval', args[1])
        elif command == "/timezone":
            if len(args) < 2:
                res = "⚠️ Формат: /timezone Asia/Tomsk"
            else:
                res = cmd_set_settings(vk_id, 'timezone', args[1])

        # 3. ДЕДЛАЙНЫ
        elif command == "/add":
            parsed = text.split(maxsplit=3)
            if len(parsed) < 4:
                res = "⚠️ Формат: /add <КОД_ПРЕДМЕТА> <ГГГГ-ММ-ДД> <НАЗВАНИЕ>"
            else:
                res = cmd_add_deadline(vk_id, parsed[1], parsed[2], parsed[3])
        elif command == "/list":
            sub_code = args[1] if len(args) > 1 else None
            res = cmd_list_deadlines(vk_id, sub_code)
        elif command == "/done":
            if len(args) < 2:
                res = "⚠️ Укажите ID: /done <id>"
            else:
                res = cmd_change_status(vk_id, int(args[1]), 'completed')
        elif command == "/cancel":
            if len(args) < 2:
                res = "⚠️ Укажите ID: /cancel <id>"
            else:
                res = cmd_change_status(vk_id, int(args[1]), 'cancelled')
        elif command == "/edit":
            parsed = text.split(maxsplit=3)
            if len(parsed) < 4:
                res = "⚠️ Формат: /edit <id> <title|description|date> <новое_значение>"
            else:
                res = cmd_edit_deadline(vk_id, int(parsed[1]), parsed[2].lower(), parsed[3])
        elif command == "/soon":
            res = cmd_soon_or_overdue(vk_id, 'soon')
        elif command == "/overdue":
            res = cmd_soon_or_overdue(vk_id, 'overdue')

        # 4. НАПОМИНАНИЯ
        elif command == "/remind":
            if len(args) < 3:
                res = "⚠️ Формат: /remind <id_дедлайна> <время>"
            else:
                res = cmd_add_remind(vk_id, int(args[1]), args[2])
        elif command == "/reminds":
            if len(args) < 2:
                res = "⚠️ Формат: /reminds <id_дедлайна>"
            else:
                res = cmd_list_reminds(vk_id, int(args[1]))
        elif command == "/unremind":
            if len(args) < 2:
                res = "⚠️ Формат: /unremind <id_напоминания>"
            else:
                res = cmd_unremind(vk_id, int(args[1]))

        # 5. ПРЕДМЕТЫ
        elif command == "/add_subject":
            parsed = text.split(maxsplit=3)
            if len(parsed) < 2:
                res = "⚠️ Формат: /add_subject <Название> [Код] [Преподаватель]"
            else:
                name = parsed[1]
                code = parsed[2] if len(parsed) > 2 else None
                teacher = parsed[3] if len(parsed) > 3 else None
                res = cmd_add_subject(vk_id, name, code, teacher)
        elif command == "/subjects":
            res = cmd_list_subjects(vk_id)

        else:
            continue

        # Отправляем сформированный бэкендом ответ пользователю в ЛС
        if res:
            vk.messages.send(user_id=vk_id, message=res, random_id=0)