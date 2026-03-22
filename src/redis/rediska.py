import redis

pool_celery = redis.ConnectionPool(host="redis_db", db=0, port=6379, decode_responses=True)
redis_celery = redis.Redis(connection_pool=pool_celery)

pool_user = redis.ConnectionPool(host="redis_db", db=1, port=6379, decode_responses=True)
redis_user = redis.Redis(connection_pool=pool_user)