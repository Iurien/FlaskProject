import os
import uuid
import sqlite3
from functools import wraps
from werkzeug.exceptions import abort
from flask import Flask, render_template, request, url_for, flash, redirect, session

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}

app = Flask(__name__)
# Обязательно замените на случайную длинную строку
app.config['SECRET_KEY'] = 'super-secret-key-change-me-12345'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# Задайте свой пароль для входа в админ-режим
app.config['ADMIN_PASSWORD'] = 'admin123'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file):
    if file and file.filename != '' and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
        return unique_name
    return None

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_project(project_id):
    conn = get_db_connection()
    project = conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone()
    conn.close()
    if project is None:
        abort(404)
    return project

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            flash('Для доступа к этой странице необходимо войти как администратор.')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        password = request.form.get('password', '')
        if password == app.config['ADMIN_PASSWORD']:
            session['logged_in'] = True
            flash('Вы вошли в режим администратора.')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Неверный пароль!')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    flash('Вы вышли из режима администратора.')
    return redirect(url_for('index'))

@app.route('/')
def index():
    category = request.args.get('category')
    conn = get_db_connection()
    if category:
        projects = conn.execute(
            'SELECT * FROM projects WHERE category = ? ORDER BY created DESC',
            (category,)
        ).fetchall()
    else:
        projects = conn.execute('SELECT * FROM projects ORDER BY created DESC').fetchall()
    conn.close()
    return render_template('index.html', projects=projects, current_category=category)

@app.route('/project/<int:project_id>')
def project_detail(project_id):
    project = get_project(project_id)
    return render_template('project.html', project=project)

@app.route('/about', methods=('GET', 'POST'))
def about():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        contact = request.form.get('contact', '').strip()
        message = request.form.get('message', '').strip()

        if not name or not contact or not message:
            flash('Пожалуйста, заполните все поля формы.')
        else:
            conn = get_db_connection()
            conn.execute(
                'INSERT INTO messages (name, contact, message) VALUES (?, ?, ?)',
                (name, contact, message)
            )
            conn.commit()
            conn.close()
            flash('Спасибо! Ваше сообщение отправлено. Я свяжусь с вами в ближайшее время.')
            return redirect(url_for('about'))

    return render_template('about.html')

@app.route('/messages')
@login_required
def messages():
    conn = get_db_connection()
    all_messages = conn.execute('SELECT * FROM messages ORDER BY created DESC').fetchall()
    conn.close()
    return render_template('messages.html', messages=all_messages)

@app.route('/messages/<int:id>/delete', methods=('POST',))
@login_required
def delete_message(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM messages WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Сообщение удалено.')
    return redirect(url_for('messages'))

@app.route('/create', methods=('GET', 'POST'))
@login_required
def create():
    if request.method == 'POST':
        title = request.form['title'].strip()
        category = request.form['category']
        description = request.form['description'].strip()
        tech_stack = request.form['tech_stack'].strip()
        project_url = request.form['project_url'].strip()
        image_file = request.files.get('image')

        if not title or not description:
            flash('Название и описание проекта обязательны!')
        else:
            image_filename = save_image(image_file)
            conn = get_db_connection()
            conn.execute(
                'INSERT INTO projects (title, category, description, tech_stack, project_url, image_filename) '
                'VALUES (?, ?, ?, ?, ?, ?)',
                (title, category, description, tech_stack, project_url, image_filename)
            )
            conn.commit()
            conn.close()
            flash('Проект успешно добавлен в портфолио!')
            return redirect(url_for('index'))

    return render_template('create.html')

@app.route('/project/<int:id>/edit', methods=('GET', 'POST'))
@login_required
def edit(id):
    project = get_project(id)

    if request.method == 'POST':
        title = request.form['title'].strip()
        category = request.form['category']
        description = request.form['description'].strip()
        tech_stack = request.form['tech_stack'].strip()
        project_url = request.form['project_url'].strip()
        image_file = request.files.get('image')

        if not title or not description:
            flash('Название и описание проекта обязательны!')
        else:
            new_image = save_image(image_file)
            image_filename = new_image if new_image else project['image_filename']

            if new_image and project['image_filename']:
                old_path = os.path.join(app.config['UPLOAD_FOLDER'], project['image_filename'])
                if os.path.exists(old_path):
                    os.remove(old_path)

            conn = get_db_connection()
            conn.execute(
                'UPDATE projects SET title = ?, category = ?, description = ?, '
                'tech_stack = ?, project_url = ?, image_filename = ? WHERE id = ?',
                (title, category, description, tech_stack, project_url, image_filename, id)
            )
            conn.commit()
            conn.close()
            flash('Изменения сохранены!')
            return redirect(url_for('project_detail', project_id=id))

    return render_template('edit.html', project=project)

@app.route('/project/<int:id>/delete', methods=('POST',))
@login_required
def delete(id):
    project = get_project(id)
    if project['image_filename']:
        img_path = os.path.join(app.config['UPLOAD_FOLDER'], project['image_filename'])
        if os.path.exists(img_path):
            os.remove(img_path)

    conn = get_db_connection()
    conn.execute('DELETE FROM projects WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash(f'Проект «{project["title"]}» удалён.')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)