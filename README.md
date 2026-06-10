# CareerStart - Служба содействия трудоустройству выпускников

Веб-приложение на Flask для автоматизации работы службы трудоустройства выпускников.

## Функционал

- **Выпускник:** регистрация, просмотр и поиск вакансий, отклики, чат с работодателем
- **Работодатель:** создание вакансий, просмотр откликов, отправка сообщений
- **Администратор:** управление пользователями, модерация вакансий, аналитика

## Технологии

- Python 3.12+
- Flask
- SQLite
- Bootstrap 5
- Chart.js

## Установка и запуск

### 1. Установи Python

Скачай с официального сайта: https://www.python.org/downloads/

**ВАЖНО:** При установке ОБЯЗАТЕЛЬНО поставь галочку "Add Python to PATH"

### 2. Скачай проект

**Способ А (через git):**

git clone https://github.com/ТВОЙ_ЛОГИН/CareerStart.git
cd CareerStart

**Если через zip то 
Установи зависимости

В терминале введи:
bash

pip install flask flask-sqlalchemy flask-login werkzeug
Если pip не работает, попробуй:
bash

python -m pip install flask flask-sqlalchemy flask-login werkzeug

Запусти приложение
bash

python app.py

Тестовые учётные записи (создаются автоматически при первом запуске)
Роль	Email	Пароль	Что можно делать
👑 Администратор	admin@careerstart.ru	admin123
🎓 Выпускник	graduate@careerstart.ru	grad123	
💼 Работодатель	employer@careerstart.ru	emp123