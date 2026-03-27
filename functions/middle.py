from os import makedirs, path
from functools import wraps
from flask import session, redirect, url_for

from functions.configs import Json
from functions.database import Database


def init():
    "Инициализация данных — aka int main(){}."
    directories = [path.join('static', 'avatars'), 'database', 'app']

    print("Create dir...")
    for directory in directories:
        makedirs(directory, exist_ok=True)

    db = Database('main.db')
    js = Json('config.json')

    db.init_db()
    config = js.read_config()
    return db, js, config


def check_login(func):
    "Проверка не вышел ли пользователь с аккаунта."
    @wraps(func)
    def decorator(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    return decorator


def get_user(uid, db):
    "Получить данные пользователя."
    row = db.connection(
        '''SELECT
            user_id,
            user_name,
            user_family,
            user_mail,
            user_avatar,
            user_create_date,
            user_last_visit
            FROM users
            WHERE user_id = ?''', (uid,), True
        )
    return dict(row) if row else None


def allowed_file(filename):
    "Проверить расширение файла."
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif', 'webp'}
