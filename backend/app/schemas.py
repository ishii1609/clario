from datetime import datetime

from pydantic import BaseModel, Field, field_validator
#pydantic is for typechecking and data validation.

class VideoCreate(BaseModel):
    url: str = Field(min_length=1)

    @field_validator("url")
    @classmethod
    def strip_url(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("URL cannot be empty.")
        return value


class VideoCreateResponse(BaseModel):
    video_id: str
    status: str


class VideoInfo(BaseModel):
    video_id: str
    url: str
    status: str
    chunk_count: int
    error: str | None
    created_at: datetime
    updated_at: datetime


class AskRequest(BaseModel):
    question: str = Field(min_length=1)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be empty.")
        return value


class AnswerSourceSchema(BaseModel):
    start_time: float
    text: str
    link: str


class AskResponse(BaseModel):
    answer: str
    sources: list[AnswerSourceSchema]
