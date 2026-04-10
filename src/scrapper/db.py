import psycopg
from src.config.settings import settings

def connect_db():
    return psycopg.connect(
        host=settings.db_host,
        user=settings.db_user,
        password=settings.db_password,
        dbname=settings.db_name,
        port=settings.db_port,
        autocommit=True
    )
