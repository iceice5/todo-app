"""HTTP routes for the Todo resource."""

from __future__ import annotations

import math
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from ..database import get_db
from ..models import Todo
from ..schemas import (
    ClearCompletedResult,
    TodoCreate,
    TodoPage,
    TodoRead,
    TodoStats,
    TodoUpdate,
)

router = APIRouter(prefix="/api/todos", tags=["todos"])

StatusFilter = Literal["all", "active", "completed"]

DEFAULT_PAGE_SIZE = 5
MAX_PAGE_SIZE = 100

# Stable ordering shared by every listing: unfinished first, newest first.
LIST_ORDER = (Todo.completed.asc(), Todo.created_at.desc(), Todo.id.desc())


def list_conditions(status_filter: StatusFilter, q: str | None) -> list[ColumnElement[bool]]:
    """Translate query parameters into reusable SQLAlchemy filters."""
    conditions: list[ColumnElement[bool]] = []
    if status_filter == "active":
        conditions.append(Todo.completed.is_(False))
    elif status_filter == "completed":
        conditions.append(Todo.completed.is_(True))
    if q and q.strip():
        conditions.append(Todo.title.ilike(f"%{q.strip()}%"))
    return conditions


def get_todo_or_404(todo_id: int, db: Session) -> Todo:
    todo = db.get(Todo, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
    return todo


@router.get("", response_model=TodoPage, summary="List todos (paginated)")
def list_todos(
    status_filter: StatusFilter = Query(default="all", alias="status"),
    q: str | None = Query(default=None, max_length=200, description="Search in titles"),
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Items per page (default 5)",
    ),
    db: Session = Depends(get_db),
) -> TodoPage:
    conditions = list_conditions(status_filter, q)

    count_stmt = select(func.count()).select_from(Todo)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = db.scalar(count_stmt) or 0
    pages = math.ceil(total / page_size)

    stmt = select(Todo)
    if conditions:
        stmt = stmt.where(*conditions)
    stmt = stmt.order_by(*LIST_ORDER).offset((page - 1) * page_size).limit(page_size)
    items = db.scalars(stmt).all()

    return TodoPage(
        items=[TodoRead.model_validate(todo) for todo in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/stats", response_model=TodoStats, summary="Get todo counters")
def get_stats(db: Session = Depends(get_db)) -> TodoStats:
    total = db.scalar(select(func.count()).select_from(Todo)) or 0
    completed = (
        db.scalar(select(func.count()).select_from(Todo).where(Todo.completed.is_(True))) or 0
    )
    return TodoStats(total=total, active=total - completed, completed=completed)


@router.post(
    "",
    response_model=TodoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a todo",
)
def create_todo(payload: TodoCreate, db: Session = Depends(get_db)) -> Todo:
    todo = Todo(title=payload.title, completed=False)
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


@router.post(
    "/clear-completed",
    response_model=ClearCompletedResult,
    summary="Delete every completed todo",
)
def clear_completed(db: Session = Depends(get_db)) -> ClearCompletedResult:
    result = db.execute(delete(Todo).where(Todo.completed.is_(True)))
    db.commit()
    return ClearCompletedResult(deleted=result.rowcount or 0)


@router.get("/{todo_id}", response_model=TodoRead, summary="Get a single todo")
def get_todo(todo_id: int, db: Session = Depends(get_db)) -> Todo:
    return get_todo_or_404(todo_id, db)


@router.patch("/{todo_id}", response_model=TodoRead, summary="Update a todo")
def update_todo(
    todo_id: int, payload: TodoUpdate, db: Session = Depends(get_db)
) -> Todo:
    todo = get_todo_or_404(todo_id, db)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in changes.items():
        setattr(todo, field, value)
    db.commit()
    db.refresh(todo)
    return todo


@router.delete(
    "/{todo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Delete a todo",
)
def delete_todo(todo_id: int, db: Session = Depends(get_db)) -> Response:
    todo = get_todo_or_404(todo_id, db)
    db.delete(todo)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
