import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database.db')
SCHEMA_PATH = os.path.join(BASE_DIR, 'schema.sql')

connection = sqlite3.connect(DB_PATH)

with open(SCHEMA_PATH, encoding='utf-8') as f:
    connection.executescript(f.read())

cur = connection.cursor()

sample_projects = [
    (
        'Корпоративный сайт и каталог услуг',
        'Сайты под ключ',
        'Разработка адаптивного многостраничного сайта с быстрой загрузкой, SEO-оптимизацией и удобной панелью управления контентом.',
        'Python, Flask, HTML5, CSS3, Bootstrap 5',
        'https://github.com',
        None
    ),
    (
        'Веб-платформа для учёта задач и клиентов',
        'Веб-приложения',
        'Полноценное веб-приложение с авторизацией пользователей, фильтрацией данных, загрузкой файлов и хранением записей в базе данных.',
        'Python, Flask, SQLite, REST API, JavaScript',
        'https://github.com',
        None
    ),
    (
        'Telegram-бот для приёма заявок и парсинга',
        'Боты и скрипты',
        'Автоматизация обработки входящих обращений клиентов с мгновенными уведомлениями в Telegram и экспортом отчётов в таблицу.',
        'Python, aiogram, SQLite, Requests',
        'https://github.com',
        None
    )
]

cur.executemany(
    "INSERT INTO projects (title, category, description, tech_stack, project_url, image_filename) VALUES (?, ?, ?, ?, ?, ?)",
    sample_projects
)

connection.commit()
connection.close()
print("База данных портфолио разработчика успешно инициализирована!")