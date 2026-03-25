import sqlite3
from os import path


class Database:
    "Database"
    def __init__(self, db_filename: str = 'main.db'):
        self.db_path = path.join('database', db_filename)

    def get_connection(self):
        "Возвращает соединение и курсор."
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn, conn.cursor()

    def connection_done(self, conn):
        "Закрывает соединение с сохранением изменений."
        try:
            conn.commit()
        finally:
            conn.close()

    def init_db(self):
        "Создает таблицы, если они не существуют."
        conn, cursor = self.get_connection()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_mail TEXT UNIQUE NOT NULL,
                user_password TEXT NOT NULL,
                user_name TEXT NOT NULL,
                user_family TEXT NOT NULL,
                user_avatar TEXT,
                user_config TEXT,
                user_session TEXT,
                user_create_date TEXT,
                user_last_visit TEXT
            )
        ''')
        self.connection_done(conn)

    def connection(self, query, params=(), fetchone=False, fetchall=False, lastrowid=False):
        """
        Вспомогательный метод, чтобы не писать каждый раз
        get_connection и connection_done вручную.
        """
        conn, cursor = self.get_connection()
        try:
            cursor.execute(query, params)
            if fetchone:
                res = cursor.fetchone()
                return res
            if fetchall:
                return cursor.fetchall()
            if lastrowid:
                last_id = cursor.lastrowid
                conn.commit()
                return last_id
            conn.commit()
        finally:
            conn.close()
