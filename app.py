from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

# ========== НАСТРОЙКА ПРИЛОЖЕНИЯ ==========
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-for-careerstart'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///careerstart.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


# ========== МОДЕЛИ БАЗЫ ДАННЫХ ==========
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='graduate')  # graduate, employer, admin
    full_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Для выпускника
    specialty = db.Column(db.String(100))
    graduation_year = db.Column(db.Integer)
    skills = db.Column(db.Text)  # JSON строка
    status = db.Column(db.String(50), default='Ищет работу')

    # Для работодателя
    company_name = db.Column(db.String(100))
    company_description = db.Column(db.Text)


class Vacancy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    salary = db.Column(db.String(50))
    location = db.Column(db.String(100))
    employment_type = db.Column(db.String(50), default='Полная занятость')
    status = db.Column(db.String(20), default='pending')  # pending, active, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employer = db.relationship('User', backref='vacancies')


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vacancy_id = db.Column(db.Integer, db.ForeignKey('vacancy.id'), nullable=False)
    graduate_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    cover_letter = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    vacancy = db.relationship('Vacancy', backref='applications')
    graduate = db.relationship('User', backref='applications')


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    vacancy_id = db.Column(db.Integer, db.ForeignKey('vacancy.id'), nullable=True)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages')
    vacancy = db.relationship('Vacancy', backref='messages')

# ========== ЗАГРУЗКА ПОЛЬЗОВАТЕЛЯ ==========
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ========== ФУНКЦИЯ ДЛЯ СОЗДАНИЯ ТЕСТОВЫХ ДАННЫХ ==========
def init_db():
    with app.app_context():
        db.create_all()

        # Проверяем, есть ли уже админ
        admin = User.query.filter_by(role='admin').first()
        if not admin:
            admin = User(
                email='admin@careerstart.ru',
                password=generate_password_hash('admin123'),
                role='admin',
                full_name='Администратор',
                is_active=True
            )
            db.session.add(admin)

            # Тестовый выпускник
            graduate = User(
                email='graduate@careerstart.ru',
                password=generate_password_hash('grad123'),
                role='graduate',
                full_name='Иван Петров',
                phone='+7 (999) 123-45-67',
                specialty='Информационные системы',
                graduation_year=2025,
                skills='["Python", "SQL", "Flask", "JavaScript"]',
                status='Ищет работу'
            )
            db.session.add(graduate)

            # Тестовый работодатель
            employer = User(
                email='employer@careerstart.ru',
                password=generate_password_hash('emp123'),
                role='employer',
                full_name='Анна Сидорова',
                phone='+7 (888) 555-33-22',
                company_name='ООО "ТехноСтарт"',
                company_description='IT-компания, разработка ПО'
            )
            db.session.add(employer)
            db.session.commit()

            # Тестовая вакансия
            vacancy = Vacancy(
                employer_id=employer.id,
                title='Junior Python Developer',
                description='Разработка веб-приложений на Flask/Django',
                requirements='Знание Python, SQL, базовое понимание ООП',
                salary='от 80 000 руб.',
                location='Москва (удаленно)',
                employment_type='Полная занятость',
                status='active'
            )
            db.session.add(vacancy)
            db.session.commit()

            print("База данных создана! Тестовые учетки:")
            print("Админ: admin@careerstart.ru / admin123")
            print("Выпускник: graduate@careerstart.ru / grad123")
            print("Работодатель: employer@careerstart.ru / emp123")


# ========== МАРШРУТЫ ==========
@app.route('/')
def index():
    vacancies = Vacancy.query.filter_by(status='active').order_by(Vacancy.created_at.desc()).limit(6).all()
    return render_template('index.html', vacancies=vacancies)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            if not user.is_active:
                flash('Аккаунт деактивирован. Обратитесь к администратору.', 'danger')
                return redirect(url_for('login'))
            login_user(user)
            flash(f'Добро пожаловать, {user.full_name or user.email}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Неверный email или пароль', 'danger')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        full_name = request.form.get('full_name')

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash('Пользователь с таким email уже существует', 'danger')
            return redirect(url_for('register'))

        user = User(
            email=email,
            password=generate_password_hash(password),
            role=role,
            full_name=full_name,
            is_active=True if role != 'employer' else False  # Работодателям нужна верификация
        )
        db.session.add(user)
        db.session.commit()

        flash('Регистрация успешна! Войдите в систему.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'graduate':
        # Статистика для выпускника
        applications_count = Application.query.filter_by(graduate_id=current_user.id).count()
        active_vacancies_count = Vacancy.query.filter_by(status='active').count()
        return render_template('dashboard.html',
                               applications_count=applications_count,
                               active_vacancies_count=active_vacancies_count)

    elif current_user.role == 'employer':
        vacancies_count = Vacancy.query.filter_by(employer_id=current_user.id).count()
        applications_count = Application.query.join(Vacancy).filter(Vacancy.employer_id == current_user.id).count()
        return render_template('dashboard.html',
                               vacancies_count=vacancies_count,
                               applications_count=applications_count)

    else:  # admin
        users_count = User.query.count()
        vacancies_count = Vacancy.query.count()
        applications_count = Application.query.count()
        return render_template('dashboard.html',
                               users_count=users_count,
                               vacancies_count=vacancies_count,
                               applications_count=applications_count)


@app.route('/vacancies')
def vacancies_list():
    vacancies = Vacancy.query.filter_by(status='active').order_by(Vacancy.created_at.desc()).all()
    return render_template('vacancies.html', vacancies=vacancies)


@app.route('/vacancy/<int:id>')
def vacancy_detail(id):
    vacancy = Vacancy.query.get_or_404(id)
    has_applied = False
    if current_user.is_authenticated and current_user.role == 'graduate':
        has_applied = Application.query.filter_by(
            vacancy_id=id,
            graduate_id=current_user.id
        ).first() is not None
    return render_template('vacancy_detail.html', vacancy=vacancy, has_applied=has_applied)


@app.route('/apply/<int:vacancy_id>', methods=['POST'])
@login_required
def apply(vacancy_id):
    if current_user.role != 'graduate':
        flash('Только выпускники могут откликаться на вакансии', 'danger')
        return redirect(url_for('vacancy_detail', id=vacancy_id))

    existing = Application.query.filter_by(
        vacancy_id=vacancy_id,
        graduate_id=current_user.id
    ).first()

    if existing:
        flash('Вы уже откликались на эту вакансию', 'warning')
        return redirect(url_for('vacancy_detail', id=vacancy_id))

    application = Application(
        vacancy_id=vacancy_id,
        graduate_id=current_user.id,
        cover_letter=request.form.get('cover_letter', '')
    )
    db.session.add(application)
    db.session.commit()

    flash('Отклик успешно отправлен!', 'success')
    return redirect(url_for('my_applications'))


@app.route('/my-applications')
@login_required
def my_applications():
    if current_user.role == 'graduate':
        applications = Application.query.filter_by(graduate_id=current_user.id).order_by(
            Application.created_at.desc()).all()
    elif current_user.role == 'employer':
        applications = Application.query.join(Vacancy).filter(Vacancy.employer_id == current_user.id).order_by(
            Application.created_at.desc()).all()
    else:
        applications = Application.query.order_by(Application.created_at.desc()).all()
    return render_template('my_applications.html', applications=applications)


@app.route('/create-vacancy', methods=['GET', 'POST'])
@login_required
def create_vacancy():
    if current_user.role != 'employer':
        flash('Доступ только для работодателей', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        vacancy = Vacancy(
            employer_id=current_user.id,
            title=request.form.get('title'),
            description=request.form.get('description'),
            requirements=request.form.get('requirements'),
            salary=request.form.get('salary'),
            location=request.form.get('location'),
            employment_type=request.form.get('employment_type'),
            status='pending'
        )
        db.session.add(vacancy)
        db.session.commit()
        flash('Вакансия создана и отправлена на модерацию', 'success')
        return redirect(url_for('dashboard'))

    return render_template('create_vacancy.html')


@app.route('/admin/users')
@login_required
def admin_users():
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    users = User.query.all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/toggle-user/<int:id>')
@login_required
def toggle_user(id):
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('Нельзя деактивировать самого себя', 'danger')
        return redirect(url_for('admin_users'))

    user.is_active = not user.is_active
    db.session.commit()
    flash(f'Пользователь {user.email} {"активирован" if user.is_active else "деактивирован"}', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/vacancies')
@login_required
def admin_vacancies():
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    vacancies = Vacancy.query.order_by(Vacancy.created_at.desc()).all()
    return render_template('admin_vacancies.html', vacancies=vacancies)


@app.route('/admin/approve-vacancy/<int:id>')
@login_required
def approve_vacancy(id):
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    vacancy = Vacancy.query.get_or_404(id)
    vacancy.status = 'active'
    db.session.commit()
    flash(f'Вакансия "{vacancy.title}" опубликована', 'success')
    return redirect(url_for('admin_vacancies'))


@app.route('/admin/reject-vacancy/<int:id>')
@login_required
def reject_vacancy(id):
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    vacancy = Vacancy.query.get_or_404(id)
    vacancy.status = 'rejected'
    db.session.commit()
    flash(f'Вакансия "{vacancy.title}" отклонена', 'warning')
    return redirect(url_for('admin_vacancies'))


@app.route('/analytics')
@login_required
def analytics():
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    # Статистика
    total_users = User.query.count()
    total_graduates = User.query.filter_by(role='graduate').count()
    total_employers = User.query.filter_by(role='employer').count()
    total_vacancies = Vacancy.query.count()
    active_vacancies = Vacancy.query.filter_by(status='active').count()
    pending_vacancies = Vacancy.query.filter_by(status='pending').count()
    rejected_vacancies = Vacancy.query.filter_by(status='rejected').count()
    total_applications = Application.query.count()

    # Статусы выпускников
    graduate_statuses = {}
    statuses = db.session.query(User.status, db.func.count()).filter(User.role == 'graduate').group_by(
        User.status).all()
    for status, count in statuses:
        graduate_statuses[status] = count

    # Последние 10 откликов
    recent_applications = Application.query.order_by(Application.created_at.desc()).limit(10).all()

    return render_template('analytics.html',
                           total_users=total_users,
                           total_graduates=total_graduates,
                           total_employers=total_employers,
                           total_vacancies=total_vacancies,
                           active_vacancies=active_vacancies,
                           pending_vacancies=pending_vacancies,
                           rejected_vacancies=rejected_vacancies,
                           total_applications=total_applications,
                           graduate_statuses=graduate_statuses,
                           recent_applications=recent_applications)
@app.route('/api/stats')
def api_stats():
    # API для графиков
    return jsonify({
        'total_users': User.query.count(),
        'active_vacancies': Vacancy.query.filter_by(status='active').count(),
        'total_applications': Application.query.count()
    })


# ========== ПОИСК ВАКАНСИЙ ДЛЯ ВЫПУСКНИКА ==========
@app.route('/vacancies/search')
def search_vacancies():
    query = request.args.get('q', '')
    salary_min = request.args.get('salary_min', '')
    location = request.args.get('location', '')

    vacancies_query = Vacancy.query.filter_by(status='active')

    if query:
        vacancies_query = vacancies_query.filter(
            db.or_(
                Vacancy.title.contains(query),
                Vacancy.description.contains(query),
                Vacancy.company_name.contains(query)
            )
        )

    if location:
        vacancies_query = vacancies_query.filter(Vacancy.location.contains(location))

    vacancies = vacancies_query.order_by(Vacancy.created_at.desc()).all()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return render_template('_vacancy_cards.html', vacancies=vacancies)

    return render_template('vacancies.html', vacancies=vacancies, search_query=query)


# ========== ПРОСМОТР ОТКЛИКНУВШИХСЯ (ДЛЯ РАБОТОДАТЕЛЯ) ==========
@app.route('/employer/vacancy/<int:vacancy_id>/applicants')
@login_required
def view_applicants(vacancy_id):
    if current_user.role != 'employer':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    vacancy = Vacancy.query.get_or_404(vacancy_id)
    if vacancy.employer_id != current_user.id:
        flash('Это не ваша вакансия', 'danger')
        return redirect(url_for('dashboard'))

    applications = Application.query.filter_by(vacancy_id=vacancy_id).all()
    return render_template('employer_applicants.html', vacancy=vacancy, applications=applications)


# ========== ОТПРАВКА СООБЩЕНИЯ ==========
@app.route('/send-message', methods=['POST'])
@login_required
def send_message():
    receiver_id = request.form.get('receiver_id')
    vacancy_id = request.form.get('vacancy_id')
    content = request.form.get('content')

    if not content:
        flash('Сообщение не может быть пустым', 'danger')
        return redirect(request.referrer)

    message = Message(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        vacancy_id=vacancy_id if vacancy_id else None,
        content=content
    )
    db.session.add(message)
    db.session.commit()

    flash('Сообщение отправлено!', 'success')
    return redirect(request.referrer)


# ========== ПРОСМОТР ДИАЛОГА ==========
@app.route('/messages/<int:user_id>')
@login_required
def view_messages(user_id):
    other_user = User.query.get_or_404(user_id)

    # Получаем все сообщения между текущим пользователем и other_user
    messages = Message.query.filter(
        db.or_(
            db.and_(Message.sender_id == current_user.id, Message.receiver_id == other_user.id),
            db.and_(Message.sender_id == other_user.id, Message.receiver_id == current_user.id)
        )
    ).order_by(Message.created_at).all()

    # Помечаем входящие сообщения как прочитанные
    for msg in messages:
        if msg.receiver_id == current_user.id and not msg.is_read:
            msg.is_read = True
    db.session.commit()

    return render_template('messages.html', other_user=other_user, messages=messages)


# ========== СПИСОК ДИАЛОГОВ ==========
@app.route('/conversations')
@login_required
def conversations():
    # Находим всех пользователей, с которыми был диалог
    sent_to = db.session.query(Message.receiver_id).filter(Message.sender_id == current_user.id).distinct()
    received_from = db.session.query(Message.sender_id).filter(Message.receiver_id == current_user.id).distinct()
    user_ids = set([r[0] for r in sent_to.union(received_from).all()])

    conversations_list = []
    for uid in user_ids:
        other = User.query.get(uid)
        if other:
            last_msg = Message.query.filter(
                db.or_(
                    db.and_(Message.sender_id == current_user.id, Message.receiver_id == uid),
                    db.and_(Message.sender_id == uid, Message.receiver_id == current_user.id)
                )
            ).order_by(Message.created_at.desc()).first()

            unread_count = Message.query.filter_by(receiver_id=current_user.id, sender_id=uid, is_read=False).count()

            conversations_list.append({
                'user': other,
                'last_message': last_msg,
                'unread_count': unread_count
            })

    return render_template('conversations.html', conversations=conversations_list)


# ========== АДМИН: РЕДАКТИРОВАНИЕ ПОЛЬЗОВАТЕЛЯ ==========
@app.route('/admin/edit-user/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_edit_user(id):
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    user = User.query.get_or_404(id)

    if request.method == 'POST':
        user.full_name = request.form.get('full_name')
        user.phone = request.form.get('phone')
        user.role = request.form.get('role')
        user.is_active = request.form.get('is_active') == 'on'

        if user.role == 'graduate':
            user.specialty = request.form.get('specialty')
            graduation_year = request.form.get('graduation_year')
            user.graduation_year = int(graduation_year) if graduation_year else None
            user.status = request.form.get('status')
        elif user.role == 'employer':
            user.company_name = request.form.get('company_name')
            user.company_description = request.form.get('company_description')

        db.session.commit()
        flash(f'Пользователь {user.email} обновлен', 'success')
        return redirect(url_for('admin_users'))

    return render_template('admin_edit_user.html', user=user)

# ========== АДМИН: УДАЛЕНИЕ ПОЛЬЗОВАТЕЛЯ ==========
@app.route('/admin/delete-user/<int:id>')
@login_required
def admin_delete_user(id):
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('Нельзя удалить самого себя', 'danger')
        return redirect(url_for('admin_users'))

    email = user.email
    db.session.delete(user)
    db.session.commit()
    flash(f'Пользователь {email} удален', 'success')
    return redirect(url_for('admin_users'))


# ========== АДМИН: ПРОСМОТР ВАКАНСИИ ПРИ МОДЕРАЦИИ (РАЗВЕРНУТО) ==========
@app.route('/admin/preview-vacancy/<int:id>')
@login_required
def admin_preview_vacancy(id):
    if current_user.role != 'admin':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    vacancy = Vacancy.query.get_or_404(id)
    return render_template('admin_preview_vacancy.html', vacancy=vacancy)


@app.route('/edit-profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name')
        current_user.phone = request.form.get('phone')

        if current_user.role == 'graduate':
            current_user.specialty = request.form.get('specialty')
            graduation_year = request.form.get('graduation_year')
            current_user.graduation_year = int(graduation_year) if graduation_year else None
            current_user.skills = request.form.get('skills')
            current_user.status = request.form.get('status')

        elif current_user.role == 'employer':
            current_user.company_name = request.form.get('company_name')
            current_user.company_description = request.form.get('company_description')

        db.session.commit()
        flash('Профиль успешно обновлен!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('edit_profile.html')

# ========== ЗАПУСК ==========
if __name__ == '__main__':
    init_db()
    app.run(debug=True)