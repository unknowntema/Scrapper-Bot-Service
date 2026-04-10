import traceback
import requests

from fastapi import APIRouter, HTTPException, status, Path, Header, Request

from src.config.settings import settings
from src.scrapper.schemas import ApiErrorResponse, AddLinkRequest, RemoveLinkRequest
from src.scrapper.service.updates import check_all_links
from src.config.logger_setup import logger
from src.scrapper.service.database import DatabaseService

db = DatabaseService()
router = APIRouter()


@router.post("/tg-chat/{id}",
             summary="Зарегистрировать чат",
             status_code=status.HTTP_200_OK,
             responses={
                 200: {"description": "Чат зарегистрирован"},
                 400: {
                     "description": "Некорректные параметры запроса",
                     "model": ApiErrorResponse
                 },
                 409: {
                     "description": "Чат уже существует",
                     "model": ApiErrorResponse
                 }
             })
async def register_chat(chat_id: int = Path(..., alias="id")):
    try:
        res = db.register_chat(chat_id)
        if res == 0:
            raise HTTPException(status_code=409, detail="Чат уже существует")

        logger.info("router post: register_chat")

    except HTTPException:
        raise
    except Exception as e:
        logger.error("register_chat_failed", error=str(e))
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.delete("/tg-chat/{id}",
               summary="Удалить чат",
               status_code=status.HTTP_200_OK,
               responses={
                   200: {"description": "Чат успешно удален"},
                   400: {
                       "description": "Некорректные параметры запроса",
                       "model": ApiErrorResponse
                   },
                   404: {
                       "description": "Чат не существует",
                       "model": ApiErrorResponse
                   }
               })
async def delete_chat(chat_id: int = Path(..., alias="id")):
    deleted = db.delete_chat(chat_id)
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Чат не существует")
    logger.info("router delete: delete_chat")
    return {"result": "ok"}



@router.get("/links",
            summary="Получить все отслеживаемые ссылки",
            status_code=status.HTTP_200_OK,
            responses={
                200: {
                    "description": "Ссылки успешно получены"
                },
                400: {
                    "description": "Некорректные параметры запроса",
                    "model": ApiErrorResponse
                },
                404: {
                    "description": "Чат не существует",
                    "model": ApiErrorResponse
                }
            })
async def get_all_links(
        req: Request,
        tg_chat_id: int = Header(..., alias="Tg-Chat-Id"),
        ):
    tags = req.query_params.getlist("tags")
    result = db.get_all_links(chat_id=tg_chat_id, tags=tags)
    if result is None:
        raise HTTPException(status_code=404, detail="Чат не существует")
    logger.info("router get: get_all_links")
    return result



@router.post("/links",
             summary="Добавить отслеживание ссылки",
             status_code=status.HTTP_200_OK,
             responses={
                 200: {
                     "description": "Ссылка успешно добавлена"
                 },
                 400: {
                     "description": "Некорректные параметры запроса",
                     "model": ApiErrorResponse
                 },
                 404: {
                     "description": "Чат не существует",
                     "model": ApiErrorResponse
                 },
                 409: {
                     "description": "Ссылка уже отслеживается",
                     "model": ApiErrorResponse
                 }
             })
async def add_link(request_body: AddLinkRequest,
                   chat_id: int = Header(..., alias="Tg-Chat-Id")):
    try:
        data = request_body.model_dump(mode="json")
        url = data["link"]
        tags = data["tags"]
        res = db.add_link(chat_id, tags=tags, url=url)
        logger.info("router post: add link")

        return res

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/links",
               summary="Убрать отслеживание ссылки",
               status_code=status.HTTP_200_OK,
               responses={
                   200: {
                       "description": "Ссылка успешно убрана"
                   },
                   400: {
                       "description": "Некорректные параметры запроса",
                       "model": ApiErrorResponse
                   },
                   404: {
                       "description": "Чат не существует или ссылка не найдена",
                       "model": ApiErrorResponse
                   }
               })
async def delete_link(request_body: RemoveLinkRequest,
                      chat_id: int = Header(..., alias="Tg-Chat-Id")):
    data = request_body.model_dump(mode="json")
    link = data["link"]
    result = db.delete_link(chat_id, url=link)
    logger.info("router delete: delete_link")

    if result["deleted"] == 0:
        raise HTTPException(status_code=404, detail="Чат не существует или ссылка не найдена")



"""
=== Эндпоинт для отладки ===
"""
@router.get("/checkupdates/{chat_id}")
async def check_updates(chat_id: int):
    updated_links = check_all_links(chat_id)
    data = {
        "chat_id": chat_id,
        "updated_links": updated_links
    }

    try:
        response = requests.post(
            url=f"{settings.bot_api_url}/updates",
            json=data,
            timeout=5
        )
        return {"bot_status_code": response.status_code}
    except requests.RequestException as e:
        logger.error("bot_request_failed", error=str(e))
        raise HTTPException(status_code=503, detail="Bot service unavailable")