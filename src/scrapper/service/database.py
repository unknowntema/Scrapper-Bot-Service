from src.scrapper.db import connect_db
from psycopg.rows import dict_row
from src.config.logger_setup import logger
from src.scrapper.schemas import LinkRow
from src.scrapper.exceptions.database_exceptions import (
    ChatNotFoundError,
    LinkAlreadyTrackedError,
)


class DatabaseService:
    def register_chat(self, chat_id: int):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chats (tg_chat_id)
                    VALUES (%s)
                    ON CONFLICT (tg_chat_id) DO NOTHING;
                """,
                    (chat_id,),
                )
                added = cur.rowcount
                logger.info("database: register_chat")

                return added

    def delete_chat(self, chat_id: int):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE
                    FROM chats
                    WHERE tg_chat_id = %s;
                """,
                    (chat_id,),
                )
                deleted = cur.rowcount
                logger.info("database: delete_chat")

                return deleted

    def add_link(self, chat_id: int, url: str, link_type: str, tags: list[str]):
        with connect_db() as conn:
            with conn.transaction():
                with conn.cursor() as cur:

                    # проверка существования чата
                    cur.execute(
                        """
                        SELECT id FROM chats WHERE tg_chat_id = %s;
                    """,
                        (chat_id,),
                    )
                    chat_row = cur.fetchone()
                    if not chat_row:
                        logger.error("database: chat_not_found", chat_id=chat_id)
                        raise ChatNotFoundError(chat_id)
                    chat_pk = chat_row[0]

                    # добавляем ссылку в отношение links, если такой еще нет и возвращаем ее id
                    cur.execute(
                        """
                        INSERT INTO links (url, link_type)
                        VALUES (%s, %s)
                        ON CONFLICT (url) DO NOTHING
                        RETURNING id as link_id;
                    """,
                        (url, link_type),
                    )
                    row = cur.fetchone()

                    # если ссылка есть, возвращаем ее айди
                    if row is None:
                        cur.execute("""SELECT id FROM links WHERE url = %s;""", (url,))
                        row = cur.fetchone()
                    link_id = row[0]

                    cur.execute(
                        """
                        INSERT INTO subscriptions (chat_id, link_id)
                        VALUES (%s, %s)
                        ON CONFLICT (chat_id, link_id) DO NOTHING
                        RETURNING id;
                    """,
                        (chat_pk, link_id),
                    )
                    row = cur.fetchone()
                    if row is None:
                        raise LinkAlreadyTrackedError(url)

                    subscription_id = row[0]
                    # если подписка есть, возвращаем ее айди

                    for tag in tags:
                        # добавляем тег в tags, если такого нет, и возвращаем айди
                        cur.execute(
                            """
                            INSERT INTO tags (name)
                            VALUES (%s)
                            ON CONFLICT (name) DO NOTHING
                            RETURNING id;
                        """,
                            (tag,),
                        )
                        row = cur.fetchone()

                        # если тег уже есть возвращаем его айди
                        if row is None:
                            cur.execute(
                                """SELECT id
                                           FROM tags
                                           WHERE name = %s;
                                        """,
                                (tag,),
                            )
                            row = cur.fetchone()

                        tag_id = row[0]

                        # добавляем данные в subscription_tags
                        cur.execute(
                            """
                            INSERT INTO subscription_tags (subscription_id, tag_id)
                            VALUES (%s, %s)
                            ON CONFLICT (subscription_id, tag_id) DO NOTHING;
                        """,
                            (subscription_id, tag_id),
                        )

    def get_all_user_links(self, chat_id: int, tags: list[str]) -> list[LinkRow]:
        """
        Получение всех ссылок конкретного пользователя из БД.
        return example: list[LinkRow(link="https://github.com/repo", tag_name="python")]
        """
        with connect_db() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                            SELECT l.url as link, t.name as tag_name
                            FROM subscriptions s
                                     JOIN links l ON s.link_id = l.id
                                     JOIN chats c ON c.id = s.chat_id
                                     LEFT JOIN subscription_tags st ON st.subscription_id = s.id
                                     LEFT JOIN tags t ON t.id = st.tag_id
                            WHERE c.tg_chat_id = %s
                              AND (%s::text[] = '{}' OR t.name = ANY (%s)); 
                            """,
                    (chat_id, tags, tags),
                )
                rows = cur.fetchall()
                logger.info("database: get_all_links")
                return [LinkRow(**row) for row in rows]

    def get_links_batch(self, link_type: str, limit: int, offset: int) -> list[dict]:
        with connect_db() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT id,
                           url,
                           link_type,
                           last_commit_date,
                           last_issue_created_date,
                           last_issue_closed_date,
                           last_pr_created_date,
                           last_pr_merged_date,
                           last_pr_closed_date,
                           last_answer_date,
                           last_comment_date
                    FROM links
                    WHERE link_type = %s
                    ORDER BY id
                    LIMIT %s OFFSET %s;
                    """,
                    (link_type, limit, offset),
                )
                return cur.fetchall()

    def get_subscribers_for_link(self, link_id: int) -> list[int]:
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                            SELECT c.tg_chat_id
                            FROM subscriptions s
                                     JOIN chats c ON c.id = s.chat_id
                            WHERE s.link_id = %s;
                            """,
                    (link_id,),
                )
                return [row[0] for row in cur.fetchall()]

    def update_link_date(self, link_id: int, field: str, value: int):
        allowed_fields = {
            "last_commit_date",
            "last_issue_created_date",
            "last_issue_closed_date",
            "last_pr_created_date",
            "last_pr_merged_date",
            "last_pr_closed_date",
            "last_answer_date",
            "last_comment_date",
        }
        if field not in allowed_fields:
            raise ValueError(f"Unknown field: {field}")

        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"UPDATE links SET {field} = %s WHERE id = %s;",
                    (value, link_id),
                )

    def delete_link(self, chat_id: int, url: str):
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM subscriptions s
                    USING chats c, links l
                    WHERE s.chat_id = c.id
                      AND s.link_id = l.id
                      AND c.tg_chat_id = %s
                      AND l.url = %s;
                """,
                    (chat_id, url),
                )
                deleted = cur.rowcount
                logger.info("database: delete_link")

                return {"deleted": deleted}
