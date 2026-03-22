import psycopg

def connect_db():
    return psycopg.connect(
        host="postgres_db",
        user="postgres",
        password="postgres",
        dbname="scrapper",
        port=5432,
        autocommit=True
    )
