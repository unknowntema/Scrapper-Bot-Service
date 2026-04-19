# **LinkTracker TelegramBot**

## **Описание**
Telegram-бот, отслеживает изменения по ссылкам и информирует пользователя.
<br>
<br>
Поддерживаемые ссылки: GitHub репозитории, StackOverflow вопросы
<br>
<br>
Поддержка отслеживания:
- GitHub: новые коммиты в дефолтной ветке, открытие/закрытие issues, открытие/одобрение/реджект pull request
- StackOverflow: новые ответы на вопрос, новые комментарии к вопросу
<br>
<br>
## **Требования**
- Docker

## **Установка**
```bash
git clone <repo_url>
cd Scrapper-Bot-Service
```

## **Использование**
### 1. Создайте .env файл в корне проекта (Scrapper-Bot-Service)

### 2. Скопируйте в него следующие переменные и замените BOT_TOKEN на Ваш реальный токен: 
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
CELERY_BEAT_INTERVAL_SECONDS=300
<br>
<br>
BATCH_SIZE=50

**Опционально: Вы также можете добавить токен GITHUB_TOKEN, чтобы увеличить лимит ежедневных запросов к API GitHub**
### 3. Запустите приложение:
```bash
docker compose up
```

### 4. Создайте отношения БД с помощью src/migrations/001_db_init.sql
```commandline
docker compose exec -T db psql -U postgres -d scrapper < ./src/migrations/001_db_init.sql
```
