from pydantic_settings import BaseSettings, SettingsConfigDict

"""
Чтение .env.local файла, валидация и сохранение в класс токена
"""


class Settings(BaseSettings):
    bot_token: str
    api_url: str
    bot_api_url: str
    model_config = SettingsConfigDict(env_file=".env.docker", env_file_encoding="utf-8")
    package_size : int = 100
    flows_number : int = 2


settings = Settings()
