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
### 1 Создайте .env.docker файл в корне проекта (project-bot-service)

### 2 Скопируте в него следующие переменные: 

BOT_TOKEN=<ваш токен>
<br>
API_URL=http://scrapper_uvicorn:8000
<br>
BOT_API_URL=http://bot_uvicorn:8001

### 3 Запустите приложение:
```bash
docker compose up
```
