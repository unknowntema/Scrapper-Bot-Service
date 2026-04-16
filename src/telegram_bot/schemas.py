from pydantic import BaseModel, AnyHttpUrl


class CheckLink(BaseModel):
    link: AnyHttpUrl

class UpdatesRequest(BaseModel):
    chat_id: int
    updated_links: list[str]
