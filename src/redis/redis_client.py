import redis
from src.config.settings import settings

pool_celery = redis.ConnectionPool(
    host=settings.redis_host_celery_tasks,
    db=settings.redis_db_celery_tasks,
    port=settings.redis_port_celery_tasks,
    decode_responses=True
)

redis_celery_tasks = redis.Redis(
    connection_pool=pool_celery
)



pool_user = redis.ConnectionPool(
    host=settings.redis_host_user_data,
    db=settings.redis_db_user_data,
    port=settings.redis_port_user_data,
    decode_responses=True
)

redis_user_data = redis.Redis(
    connection_pool=pool_user
)