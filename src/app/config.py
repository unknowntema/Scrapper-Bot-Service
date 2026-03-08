from pydantic_settings import BaseSettings, SettingsConfigDict

"""
Чтение .env файла, валидация и сохранение в класс токена
"""


class Settings(BaseSettings):
    bot_token: str
    api_url: str
    bot_api_url: str
    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
