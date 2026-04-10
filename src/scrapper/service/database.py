from src.scrapper.db import connect_db
from psycopg.rows import dict_row
from src.config.logger_setup import logger


class DatabaseService:
    def register_chat(self, chat_id: int):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO chats (tg_chat_id)
                    VALUES (%s)
                    ON CONFLICT (tg_chat_id) DO NOTHING;
                """, (chat_id,))
                added = cur.rowcount
                conn.commit()
                logger.info("database: register_chat")

                return added

    def delete_chat(self, chat_id: int):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    DELETE
                    FROM chats
                    WHERE tg_chat_id = %s;
                """, (chat_id,))
                deleted = cur.rowcount
                conn.commit()
                logger.info("database: delete_chat")

                return deleted

    def add_link(self, chat_id: int, url: str, tags: list[str]):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id FROM chats WHERE tg_chat_id = %s;
                """, (chat_id,))
                chat_row = cur.fetchone()
                if not chat_row:
                    raise ValueError("Chat not found")
                chat_pk = chat_row[0]

                cur.execute("""
                    INSERT INTO links (url)
                    VALUES (%s)
                    ON CONFLICT (url) DO NOTHING;
                """, (url,))

                cur.execute("""
                    SELECT id FROM links WHERE url = %s;
                """, (url,))
                link_pk = cur.fetchone()[0]

                cur.execute("""
                    INSERT INTO subscriptions (chat_id, link_id)
                    VALUES (%s, %s)
                    ON CONFLICT (chat_id, link_id) DO NOTHING;
                """, (chat_pk, link_pk))

                cur.execute("""
                    SELECT id
                    FROM subscriptions
                    WHERE chat_id = %s AND link_id = %s;
                """, (chat_pk, link_pk))
                subscription_pk = cur.fetchone()[0]

                for tag in tags:
                    cur.execute("""
                        INSERT INTO tags (name)
                        VALUES (%s)
                        ON CONFLICT (name) DO NOTHING;
                    """, (tag,))

                    cur.execute("""
                        SELECT id
                        FROM tags
                        WHERE name = %s;
                    """, (tag,))
                    tag_pk = cur.fetchone()[0]

                    cur.execute("""
                        INSERT INTO subscription_tags (subscription_id, tag_id)
                        VALUES (%s, %s)
                        ON CONFLICT (subscription_id, tag_id) DO NOTHING;
                    """, (subscription_pk, tag_pk))

                conn.commit()
                logger.info("database: add_link")


    def get_all_links(self, chat_id: int, tags: list[str]):
        with connect_db() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("""
                    SELECT id
                    FROM chats
                    WHERE tg_chat_id = %s;
                """, (chat_id,))
                chat_row = cur.fetchone()

                if not chat_row:
                    logger.error("DataBase: Chat not found")
                    return None

                if not tags:
                    cur.execute("""
                        SELECT c.tg_chat_id, l.id, l.url, l.last_state, t.name as tag_name
                        FROM subscriptions s
                        JOIN links l ON s.link_id = l.id
                        JOIN chats c ON c.id = s.chat_id
                        FULL JOIN subscription_tags st ON st.subscription_id = s.id
                        FULL JOIN tags t ON t.id = st.tag_id
                        WHERE c.tg_chat_id = %s;
                    """, (chat_id,))
                    rows = cur.fetchall()
                    logger.info("database: get_all_links")

                    return rows

                cur.execute("""
                    SELECT DISTINCT c.tg_chat_id, l.id as link_id, l.url, l.last_state, t.name as tag_name
                    FROM subscriptions s
                    JOIN chats c ON c.id = s.chat_id
                    JOIN links l ON l.id = s.link_id
                    JOIN subscription_tags st ON st.subscription_id = s.id
                    JOIN tags t ON t.id = st.tag_id
                    WHERE c.tg_chat_id = %s
                      AND t.name = ANY(%s);
                """, (chat_id, tags))
                rows = cur.fetchall()
                return rows

    def update_link_state(self, link_id: int, last_state: str):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE links
                    SET last_state = %s
                    WHERE id = %s;
                """, (last_state, link_id))
                conn.commit()

    def delete_link(self, chat_id: int, url: str):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    DELETE FROM subscriptions s
                    USING chats c, links l
                    WHERE s.chat_id = c.id
                      AND s.link_id = l.id
                      AND c.tg_chat_id = %s
                      AND l.url = %s;
                """, (chat_id, url))
                deleted = cur.rowcount
                conn.commit()
                logger.info("database: delete_link")

                return {"deleted": deleted}

    def get_all_chat_ids(self):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                            SELECT tg_chat_id
                            FROM chats;
                            """)
                rows = cur.fetchall()
                return [row[0] for row in rows]

