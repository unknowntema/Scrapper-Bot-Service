# **LinkTracker TelegramBot**

## **Описание**
Telegram-бот, который отслеживает изменения на веб-страницах и оперативно информирует пользователя.
<br>
<br>
Поддерживаемые ссылки: GitHub репозитории, StackOverflow вопросы

## **Требования**
- Docker

## **Установка**
```bash
git clone <repo_url>
cd project-bot-service
```

## **Использование**
### 1. Создайте .env.docker файл в корне проекта (project-bot-service)

### 2. Скопируте в него следующие переменные и замените BOT_TOKEN на Ваш реальный токен: 
<br>
BOT_TOKEN=your_token
<br>
<br>
SCRAPPER_API_URL=http://scrapper_uvicorn:8000
<br>
BOT_API_URL=http://bot_uvicorn:8001
<br>
<br>
DB_HOST=db
<br>
DB_USER=postgres
<br>
DB_PASSWORD=postgres
<br>
DB_NAME=scrapper
<br>
DB_PORT=5432
<br>
<br>
REDIS_HOST_CELERY_TASKS=redis_db
<br>
REDIS_PORT_CELERY_TASKS=6379
<br>
REDIS_DB_CELERY_TASKS=0
<br>
<br>
REDIS_HOST_USER_DATA=redis_db
<br>
REDIS_PORT_USER_DATA=6379
<br>
REDIS_DB_USER_DATA=1
<br>
REDIS_USER_DATA_TTL=3600
<br>
<br>
CELERY_BEAT_INTERVAL_SECONDS=15
<br>
<br>
BATCH_SIZE=50

**Опционально: Вы также можете добавить токен GITHUB_TOKEN, чтобы увеличить лимит ежедневных запросов к API GitHub**

### 3. Создайте отношения БД с помощью src/migrations/001_db_init.sql

### 4. Запустите приложение:
```bash
docker compose up
```
