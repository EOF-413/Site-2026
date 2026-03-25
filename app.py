from os import path, makedirs
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, session, render_template, request, redirect, url_for, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash

from functions.configs import Json
from functions.database import Database


# < ========= Инициализация данных aka int main(){} ========= >
def init():
    makedirs(path.join('static', 'avatars'), exist_ok=True)
    makedirs('database', exist_ok=True)
    makedirs('app', exist_ok=True)

    app = Flask("flask_folder")
    db = Database('main.db')
    js = Json('config.json')

    config = js.read_config()
    app.secret_key = config.get('secret_key')
    app.permanent_session_lifetime = timedelta(10)

    db.init_db()
    return app, db, js, config


app, db, js, config = init()


# < ========= Проверка не вышел ли пользователь с аккаунта ========= >
def check_login(func):
    @wraps(func)
    def decorator(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    return decorator


# < ========= Получить данные пользователя ========= >
def get_user(uid):
    row = db.connection(
        '''SELECT
            user_id,
            user_name,
            user_family,
            user_mail,
            user_avatar,
            user_session,
            user_create_date,
            user_last_visit
            FROM users
            WHERE user_id = ?''', (uid,), True
        )
    return dict(row) if row else None


def allowed_file(filename):
    """Проверка разрешённого расширения файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif', 'webp'}


# < ========= Отправка данных на сайт ========= >
@app.route('/')
def index():
    user_data = {}
    if 'user_id' in session:
        user_data = get_user(session['user_id'])
        if not user_data or not user_data.get("user_session"):
            session.pop('user_id', None)
            user_data = {}

        if user_data.get('user_avatar'):
            if user_data['user_avatar'].startswith('static/'):
                user_data['user_avatar'] = '/' + user_data['user_avatar']
        return render_template("index.html", is_auth=True, **user_data, **config)
    return render_template("register.html", is_auth=False, **user_data, **config)



# < ========= Вход в аккаунт ========= >
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('user_mail').strip().lower()
        password = request.form.get('user_password').strip().lower()
        remember_me = request.form.get("deep") == 'on'

        user = db.connection('SELECT user_id, user_password FROM users WHERE user_mail = ?', (email,), True)

        if user and check_password_hash(user['user_password'], password):
            session.clear()
            session['user_id'] = user['user_id']

            last_visit = datetime.now().strftime('%d.%m.%Y, %H:%M')

            db.connection("UPDATE users SET user_session = ?, user_last_visit = ? WHERE user_id = ?", (str(remember_me), last_visit, user['user_id']))
            return redirect(url_for('index'))
        flash('Неверный логин или пароль', 'error')
    return render_template('login.html')


# < ========= Регистрация нового аккаунта ========= >
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('user_mail').strip().lower()
        password = request.form.get('user_password').strip().lower()
        if len(password) >= 8:
            if '@' in email and '.' in email:
                name = request.form.get('name').strip()
                family = request.form.get('family').strip()
                hashed_pw = generate_password_hash(password)
                now = datetime.now().strftime('%d.%m.%Y, %H:%M')
                try:
                    session["user_id"] = db.connection('''
                        INSERT INTO users (
                            user_mail,
                            user_password,
                            user_name,
                            user_family,
                            user_session,
                            user_create_date,
                            user_last_visit
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)''', (
                            email,
                            hashed_pw,
                            name,
                            family,
                            "True",
                            now,
                            now
                        ), lastrowid=True)
                    return redirect(url_for('index'))
                except Exception as e:
                    print("Error:", e)
                    flash('Ошибка: возможно, такой email уже зарегистрирован', 'error')
            else:
                flash('Такая почта не подойдёт', 'error')
        else:
            flash('Слишком простой пароль', 'error')
    return render_template('register.html')


# < ========= Выход из аккаутна ========= >
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# ========= Смена аватарки =========
@app.route('/upload_avatar', methods=['POST'])
@check_login
def upload_avatar():
    try:
        if 'avatar_file' not in request.files:
            flash('Файл не выбран', 'error')
            return redirect(url_for('index', tab='settings'))

        file = request.files['avatar_file']

        if file.filename == '':
            flash('Файл не выбран', 'error')
            return redirect(url_for('index', tab='settings'))

        if not allowed_file(file.filename):
            flash('Недопустимый формат файла. Разрешены: PNG, JPG, JPEG, GIF', 'error')
            return redirect(url_for('index', tab='settings'))

        user_id = session.get('user_id')

        filename = f"user_{user_id}.png"

        relative_path = path.join('static', 'avatars', filename).replace('\\', '/')

        filepath = path.join(path.join('static', 'avatars'), filename)

        file.save(filepath)

        db.connection(
            'UPDATE users SET user_avatar = ? WHERE user_id = ?', (relative_path, user_id))

        flash('Аватар успешно обновлён', 'success')
        return redirect(url_for('index', tab='settings'))

    except Exception as e:
        print(f"Ошибка при загрузке аватара: {e}")
        flash('Произошла ошибка при загрузке файла', 'error')
        return redirect(url_for('index', tab='settings'))


# ========= Обновление профиля =========
@app.route('/update_profile', methods=['POST'])
@check_login
def update_profile():
    """Обновление данных профиля пользователя"""
    try:
        uid = session.get('user_id')
        if not uid:
            return jsonify({'success': False, 'error': 'Не авторизован'})

        user_name = request.form.get('user_name', '').strip()
        user_family = request.form.get('user_family', '').strip()
        user_mail = request.form.get('user_mail', '').strip()

        if not user_name or not user_family:
            return jsonify({
                'success': False, 
                'error': 'Имя и фамилия обязательны для заполнения'
            })

        if not user_mail:
            return jsonify({
                'success': False, 
                'error': 'Email обязателен для заполнения'
            })

        existing_user = db.connection('SELECT user_id FROM users WHERE user_mail = ? AND user_id != ?',
                                    (user_mail, uid), True)

        if existing_user:
            return jsonify({
                'success': False, 
                'error': 'Этот email уже используется другим пользователем'
            })

        db.connection(
            'UPDATE users SET user_name = ?, user_family = ?, user_mail = ? WHERE user_id = ?',
            (user_name, user_family, user_mail, uid)
        )

        session['user_name'] = user_name
        session['user_family'] = user_family
        session['user_mail'] = user_mail

        return jsonify({
            'success': True,
            'user_name': user_name,
            'user_family': user_family,
            'user_mail': user_mail
        })

    except Exception as e:
        print(f"Ошибка при обновлении профиля: {e}")
        return jsonify({
            'success': False, 
            'error': 'Произошла ошибка при сохранении данных'
        })

app.run(debug=True, port=5000)
