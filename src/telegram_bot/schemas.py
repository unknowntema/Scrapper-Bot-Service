from pydantic import BaseModel, AnyHttpUrl


class CheckLink(BaseModel):
    link: AnyHttpUrl
