from fastapi import APIRouter, HTTPException, status, Path, Header, Request, Depends

from src.scrapper.exceptions.database_exceptions import (
    ChatNotFoundError,
    LinkAlreadyTrackedError,
)
from src.scrapper.schemas import (
    ApiErrorResponse,
    AddLinkRequest,
    RemoveLinkRequest,
    LinkWithTags,
)
from src.config.logger_setup import logger
from src.scrapper.service.database import DatabaseService

router = APIRouter()


def get_db() -> DatabaseService:
    return DatabaseService()


@router.post(
    "/tg-chat/{id}",
    summary="Зарегистрировать чат",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Чат зарегистрирован"},
        400: {
            "description": "Некорректные параметры запроса",
            "model": ApiErrorResponse,
        },
        409: {"description": "Чат уже существует", "model": ApiErrorResponse},
    },
)
async def register_chat(
    chat_id: int = Path(..., alias="id"), db: DatabaseService = Depends(get_db)
):
    try:
        res = db.register_chat(chat_id)
        if res == 0:
            raise HTTPException(status_code=409, detail="Чат уже существует")

        logger.info("router post: register_chat")

    except HTTPException:
        raise
    except Exception:
        logger.exception("register_chat_failed")
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.delete(
    "/tg-chat/{id}",
    summary="Удалить чат",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Чат успешно удален"},
        400: {
            "description": "Некорректные параметры запроса",
            "model": ApiErrorResponse,
        },
        404: {"description": "Чат не существует", "model": ApiErrorResponse},
    },
)
async def delete_chat(
    chat_id: int = Path(..., alias="id"), db: DatabaseService = Depends(get_db)
):
    deleted = db.delete_chat(chat_id)
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Чат не существует")
    logger.info("router delete: delete_chat")
    return {"result": "ok"}


@router.get(
    "/links",
    summary="Получить все отслеживаемые ссылки",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Ссылки успешно получены"},
        400: {
            "description": "Некорректные параметры запроса",
            "model": ApiErrorResponse,
        },
        404: {"description": "Чат не существует", "model": ApiErrorResponse},
    },
)
async def get_all_links(
    req: Request,
    tg_chat_id: int = Header(..., alias="Tg-Chat-Id"),
    db: DatabaseService = Depends(get_db),
):
    tags = req.query_params.getlist("tags")
    result = db.get_all_user_links(chat_id=tg_chat_id, tags=tags)
    grouped: dict[str, list[str]] = {}
    for item in result:
        if item.link not in grouped:
            grouped[item.link] = []
        if item.tag_name is not None:
            grouped[item.link].append(item.tag_name)

    logger.info("router get: get_all_links")
    return [
        LinkWithTags(link=link, tags=link_tags) for link, link_tags in grouped.items()
    ]


@router.post(
    "/links",
    summary="Добавить отслеживание ссылки",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Ссылка успешно добавлена"},
        400: {
            "description": "Некорректные параметры запроса",
            "model": ApiErrorResponse,
        },
        404: {"description": "Чат не существует", "model": ApiErrorResponse},
        409: {"description": "Ссылка уже отслеживается", "model": ApiErrorResponse},
    },
)
async def add_link(
    request_body: AddLinkRequest,
    chat_id: int = Header(..., alias="Tg-Chat-Id"),
    db: DatabaseService = Depends(get_db),
):
    try:
        data = request_body.model_dump(mode="json")
        url = data["link"]
        tags = data["tags"]
        link_type = data["link_type"]
        db.add_link(chat_id, tags=tags, url=url, link_type=link_type)
        logger.info("router post: add link")
        return

    except ChatNotFoundError:
        raise HTTPException(status_code=404, detail="Чат не существует")
    except LinkAlreadyTrackedError:
        raise HTTPException(status_code=409, detail="Ссылка уже отслеживается")


@router.delete(
    "/links",
    summary="Убрать отслеживание ссылки",
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Ссылка успешно убрана"},
        400: {
            "description": "Некорректные параметры запроса",
            "model": ApiErrorResponse,
        },
        404: {
            "description": "Чат не существует или ссылка не найдена",
            "model": ApiErrorResponse,
        },
    },
)
async def delete_link(
    request_body: RemoveLinkRequest,
    chat_id: int = Header(..., alias="Tg-Chat-Id"),
    db: DatabaseService = Depends(get_db),
):
    data = request_body.model_dump(mode="json")
    link = data["link"]
    result = db.delete_link(chat_id, url=link)
    logger.info("router delete: delete_link")

    if result["deleted"] == 0:
        raise HTTPException(
            status_code=404, detail="Чат не существует или ссылка не найдена"
        )
