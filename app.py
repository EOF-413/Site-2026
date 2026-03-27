from os import path
from datetime import datetime, timedelta
from flask import Flask, session, render_template, request, redirect, url_for, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash

from functions.middle import init, get_user, check_login, allowed_file

db, js, config = init()

app = Flask(__name__)
app.secret_key = config.get('secret_key')
app.permanent_session_lifetime = timedelta(minutes=10)


@app.route('/')
def index():
    "Отправка данных на сайт."
    user_data = {}
    if 'user_id' in session:
        user_data = get_user(session['user_id'], db)
        if not user_data:
            session.pop('user_id', None)
            user_data = {}

        if user_data.get('user_avatar'):
            if user_data['user_avatar'].startswith('static/'):
                user_data['user_avatar'] = '/' + user_data['user_avatar']
        return render_template("index.html", is_auth=True, **user_data, **config)
    return render_template("register.html", is_auth=False, **user_data, **config)


@app.route('/login', methods=['GET', 'POST'])
def login():
    "Вход в аккаунт."
    if request.method == 'POST':
        email = request.form.get('user_mail').strip().lower()
        password = request.form.get('user_password').strip().lower()

        user = db.connection('SELECT user_id, user_password FROM users WHERE user_mail = ?', (email,), True)

        if user and check_password_hash(user['user_password'], password):
            session.clear()
            session['user_id'] = user['user_id']

            last_visit = datetime.now().strftime('%d.%m.%Y, %H:%M')

            db.connection("UPDATE users SET user_last_visit = ? WHERE user_id = ?", (last_visit, user['user_id']))
            return redirect(url_for('index'))
        flash('Неверный логин или пароль', 'error')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    "Регистрация нового аккаунта."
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
                            user_create_date,
                            user_last_visit
                        )
                        VALUES (?, ?, ?, ?, ?, ?)''', (
                            email,
                            hashed_pw,
                            name,
                            family,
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


@app.route('/logout')
def logout():
    "Выход из аккаутна."
    session.clear()
    return redirect(url_for('index'))


@app.route('/upload_avatar', methods=['POST'])
@check_login
def upload_avatar():
    "Смена аватарки."
    try:
        if 'avatar_file' not in request.files:
            flash('Файл не выбран', 'error')
            return redirect(url_for('index', tab='settings'))

        file = request.files['avatar_file']

        if file.filename == '':
            flash('Файл не выбран', 'error')
            return redirect(url_for('index', tab='settings'))

        if not allowed_file(file.filename):
            flash('Недопустимый формат файла. Разрешены: PNG, JPG, JPEG, GIF, WEBP', 'error')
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


@app.route('/update_profile', methods=['POST'])
@check_login
def update_profile():
    "Обновление профиля."
    try:
        uid = session.get('user_id')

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
        return jsonify({'success': False, 'error': 'Произошла ошибка при сохранении данных'})


app.run(port=5000)
