"""Pydantic schemas for request validation and API responses."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator


class TodoCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Write the project README"])

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class TodoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    completed: bool | None = None

    @field_validator("title", mode="before")
    @classmethod
    def strip_optional_title(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class TodoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    completed: bool
    created_at: datetime
    updated_at: datetime

    @field_serializer("created_at", "updated_at")
    def serialize_datetime(self, value: datetime) -> str:
        """Always expose an explicit UTC offset, including for SQLite's naive values."""
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()


class TodoPage(BaseModel):
    """One page of todos plus the counters needed to render a pager."""

    items: list[TodoRead]
    total: int
    page: int
    page_size: int
    pages: int


class TodoStats(BaseModel):
    total: int
    active: int
    completed: int


class ClearCompletedResult(BaseModel):
    deleted: int
