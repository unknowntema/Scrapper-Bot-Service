from fastapi import APIRouter, HTTPException, status, Path, Response, Header

from src.app.config import settings
from src.scrapper.schemas import ApiErrorResponse, ListLinksResponse, LinkResponse, AddLinkRequest, RemoveLinkRequest
from src.scrapper.storage import local_storage
from src.scrapper.service import check_all_links
import requests

router = APIRouter()

@router.post("/tg-chat/{id}",
             summary="Зарегистрировать чат",
             status_code=status.HTTP_200_OK,
             responses={
                 200: {
                     "description": "Чат зарегистрирован"},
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
    if chat_id in local_storage:
        err = ApiErrorResponse(
            description="Чат уже существует",
            code="CHAT_ALREADY_EXISTS",
            exceptionName="ConflictError",
            exceptionMessage=f"Chat {chat_id} already exists",
            stacktrace=[]
        )
        raise HTTPException(status_code=409, detail=err.model_dump())
    local_storage[chat_id] = []
    return Response(status_code=200)

@router.delete("/tg-chat/{id}",
               summary="Удалить чат",
               status_code=status.HTTP_200_OK,
               responses={
                   200: {
                       "description": "Чат успешно удален"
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

async def delete_chat(chat_id: int = Path(..., alias="id")):
    if chat_id in local_storage:
        local_storage.pop(chat_id)
        return Response(status_code=200)
    else:
        err = ApiErrorResponse(
            description="Чат не существует",
            code="CHAT_NOT_EXISTS",
            exceptionName="NotFoundError",
            exceptionMessage=f"Chat {chat_id} doesn't exist",
            stacktrace=[]
        )
        raise HTTPException(status_code=404, detail=err.model_dump())


@router.get("/links",
            summary="Получить все отслеживаемые ссылки",
            status_code=status.HTTP_200_OK,
            responses={
                200: {
                    "description": "Ссылки успешно получены",
                    "model": LinkResponse
                },
                400: {
                    "description": "Некорректные параметры запроса",
                    "model": ApiErrorResponse
                },
                404: {
                    "description": "Чат не существует",
                    "model": ApiErrorResponse
                }
            }
            )

async def get_all_links(tg_chat_id: int = Header(..., alias="Tg-Chat-Id")):
    if tg_chat_id in local_storage:
        links = [
            LinkResponse(
                id=i+1,
                url=item["link"],
                tags=item.get("tags", []),
                filters=item.get("filters", [])
            )
            for i, item in enumerate(local_storage[tg_chat_id])
        ]
        return ListLinksResponse(links=links,
                                 size=len(links))
    else:
        err = ApiErrorResponse(
            description="Чат не существует",
            code="CHAT_NOT_EXISTS",
            exceptionName="NotFoundError",
            exceptionMessage=f"Chat {tg_chat_id} doesn't exist",
            stacktrace=[]
        )
        raise HTTPException(status_code=404, detail=err.model_dump())

@router.post("/links",
             summary="Добавить отслеживание ссылки",
             status_code=status.HTTP_200_OK,
             responses={
                 200: {
                     "description": "Ссылка успешно добавлена",
                     "model": LinkResponse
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
             }
             )
async def add_link(request_body: AddLinkRequest,
                   chat_id: int = Header(..., alias="Tg-Chat-Id")):
    if chat_id in local_storage:
        data = request_body.model_dump(mode="json")
        data["last_state"] = None
        if data["link"] in [l["link"] for l in local_storage[chat_id]]:
            err = ApiErrorResponse(
                description="Ссылка уже отслеживается",
                code="LINK_IS_ALREADY_TRACKED",
                exceptionName="ConflictError",
                exceptionMessage=f"Link {data['link']} is already tracked",
                stacktrace=[]
            )
            raise HTTPException(status_code=409, detail=err.model_dump())

        else:
            local_storage[chat_id].append(data)
    else:
        err = ApiErrorResponse(
            description="Чат не существует",
            code="CHAT_NOT_EXISTS",
            exceptionName="NotFoundError",
            exceptionMessage=f"Chat {chat_id} doesn't exist",
            stacktrace=[]
        )
        raise HTTPException(status_code=404, detail=err.model_dump())


@router.delete("/links",
               summary="Убрать отслеживание ссылки",
               status_code=status.HTTP_200_OK,
                responses={
                 200: {
                     "description": "Ссылка успешно убрана",
                     "model": LinkResponse
                 },
                 400: {
                     "description": "Некорректные параметры запроса",
                     "model": ApiErrorResponse
                 },
                 404: {
                     "description": "Чат не существует или ссылка не найдена",
                     "model": ApiErrorResponse
                 }
                }
               )

async def delete_link(request_body: RemoveLinkRequest,
                      chat_id: int = Header(..., alias="Tg-Chat-Id")):
    if chat_id in local_storage:
        data = request_body.model_dump()
        for index, value in enumerate(local_storage[chat_id]):
            if str(value["link"]) == str(data["link"]):
                local_storage[chat_id].pop(index)
                return

        err = ApiErrorResponse(
            description="Ссылка не найдена",
            code="LINK_NOT_EXISTS",
            exceptionName="NotFoundError",
            exceptionMessage=f"Link doesn't exist",
            stacktrace=[]
        )
        raise HTTPException(status_code=404, detail=err.model_dump())
    else:
        err = ApiErrorResponse(
            description="Чат не существует",
            code="CHAT_NOT_EXISTS",
            exceptionName="NotFoundError",
            exceptionMessage=f"Chat {chat_id} doesn't exist",
            stacktrace=[]
        )
        raise HTTPException(status_code=404, detail=err.model_dump())


@router.get("/checkupdates/{chat_id}")
async def check_updates(chat_id: int):
    updated_links = check_all_links(chat_id)
    data = {"chat_id": chat_id,
            "updated_links": updated_links}
    response = requests.post(url=f"{settings.bot_api_url}/updates", json=data, timeout=10)


