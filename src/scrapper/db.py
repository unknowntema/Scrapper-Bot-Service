from psycopg_pool import ConnectionPool
from src.config.settings import settings

pool = ConnectionPool(
    conninfo=(
        f"host={settings.db_host} "
        f"port={settings.db_port} "
        f"user={settings.db_user} "
        f"password={settings.db_password} "
        f"dbname={settings.db_name}"
    ),
    min_size=2,
    max_size=10,
)


def connect_db():
    return pool.connection()
