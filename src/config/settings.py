from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # токен бота
    bot_token: str

    # url для запросов к api scrapper
    scrapper_api_url: str
    # url для запросов к api bot
    bot_api_url: str

    # настройка конфигураций базы данных
    db_host: str
    db_user: str
    db_password: str
    db_name: str
    db_port: int

    # настройка редис для очереди celery tasks
    redis_host_celery_tasks: str
    redis_port_celery_tasks: int
    redis_db_celery_tasks: int

    # настройка редис для хранения user data
    redis_host_user_data: str
    redis_port_user_data: int
    redis_db_user_data: int
    redis_user_data_ttl: (
        int  # время хранения состояние и временных данных в базе редиса
    )

    # частота проверки ссылок пользователя
    celery_beat_interval_seconds: int

    # токен GitHub для увеличения количества запросов в день
    github_token: str = ""

    # Размер пакета ссылок, выгружаемый из бд
    batch_size: int

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
