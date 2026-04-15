from pydantic import BaseModel, AnyHttpUrl


class LinkResponse(BaseModel):
    id: int
    url: AnyHttpUrl
    tags: list[str]
    filters: list[str]


class ApiErrorResponse(BaseModel):
    description: str
    code: str
    exceptionName: str
    exceptionMessage: str
    stacktrace: list[str]


class AddLinkRequest(BaseModel):
    link: AnyHttpUrl
    tags: list[str]
    filters: list[str]


class ListLinksResponse(BaseModel):
    links: list[LinkResponse]
    size: int


class RemoveLinkRequest(BaseModel):
    link: AnyHttpUrl


class CheckLink(BaseModel):
    link: AnyHttpUrl


class UpdatesRequest(BaseModel):
    chat_id: int
    updated_links: list[str]


class LinkRow(BaseModel):
    subscription_id: int
    link: str
    last_state: str | None = None
    tag_name: str | None = None


class LinkWithTags(BaseModel):
    link: str
    tags: list[str]
