# User cabinet ML

# User Cabinet for ML Service

Веб-приложение для управления взаимодействием пользователей с моделью машинного обучения:
- Регистрация и аутентификация пользователей
- Управление балансом (в условных кредитах)
- Отправку запросов на предсказание тональности текста
- Просмотр истории предсказаний и транзакций
- Поддержка REST API и Telegram-бота

Технологии: **Python, FastAPI, SQLAlchemy, RabbitMQ, Docker, Jinja2**.

Сервис для анализа тональности текста с поддержкой:
- Веб-интерфейса (FastAPI + Jinja2)
- REST API (Swagger UI)
- Telegram-бота
- Асинхронной обработки через RabbitMQ и ML-воркер

# Требования

- Docker и Docker Compose
- Python 3.12

1. Клонируйте репозиторий и перейдите в папку проекта:
   git clone <ваш-репозиторий>
   cd ml-service

2. Создайте .env файл на основе шаблона .env.template

3. Соберите образы:
   docker-compose build

4. Запуск сервисов:
   docker-compose up -d

5. Сервисы будут доступны по адресам:
- Web UI: http://localhost
- REST API (Swagger): http://localhost/docs
- Telegram-бот: настройте BOT_TOKEN в .env и запустите бота (/bot)

6. Запуск тестов:
   docker-compose exec app python -m pytest tests/ -v

7. Для остановки:
   docker-compose down