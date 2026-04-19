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
    link_type: str


class ListLinksResponse(BaseModel):
    links: list[LinkResponse]
    size: int


class RemoveLinkRequest(BaseModel):
    link: AnyHttpUrl


class CheckLink(BaseModel):
    link: AnyHttpUrl


class LinkRow(BaseModel):
    link: str
    tag_name: str | None = None


class LinkWithTags(BaseModel):
    link: str
    tags: list[str]
