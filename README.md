# **LinkTracker TelegramBot**

## **Описание**
Telegram-бот, который отслеживает изменения на веб-страницах и оперативно информирует пользователя.

## **Требования**
- Python 3.11+
- Poetry

## **Установка**
```bash
git clone <repo_url>
cd project-bot-service
poetry install
```

## **Использование**
### 1 Создайте .env файл в корне проекта (project-bot-service)

### 2 Создайте следующие переменные: 

BOT_TOKEN="<ваш токен>"
<br>
API_URL="http://127.0.0.1:8000"
<br>
BOT_API_URL="http://127.0.0.1:8001"

### 3 Запустите API Scrapper и API Bot:
```bash
uvicorn src.scrapper.main:app --reload
```
```bash
uvicorn src.app.main:bot_app --reload --port 8001
```
### 4 На данном этапе celery реализован не до конца и проверка изменений по ссылке осуществляется вручную через адресную строку. Для этого нужно ввести:
http://127.0.0.1:8000/checkupdates/id_tg_чата
