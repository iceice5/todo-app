"""HTTP routes for the Todo resource."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Todo
from ..schemas import ClearCompletedResult, TodoCreate, TodoRead, TodoStats, TodoUpdate

router = APIRouter(prefix="/api/todos", tags=["todos"])

StatusFilter = Literal["all", "active", "completed"]


def get_todo_or_404(todo_id: int, db: Session) -> Todo:
    todo = db.get(Todo, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
    return todo


@router.get("", response_model=list[TodoRead], summary="List todos")
def list_todos(
    status_filter: StatusFilter = Query(default="all", alias="status"),
    q: str | None = Query(default=None, max_length=200, description="Search in titles"),
    db: Session = Depends(get_db),
) -> list[Todo]:
    stmt = select(Todo)
    if status_filter == "active":
        stmt = stmt.where(Todo.completed.is_(False))
    elif status_filter == "completed":
        stmt = stmt.where(Todo.completed.is_(True))
    if q and q.strip():
        stmt = stmt.where(Todo.title.ilike(f"%{q.strip()}%"))
    stmt = stmt.order_by(Todo.completed.asc(), Todo.created_at.desc(), Todo.id.desc())
    return list(db.scalars(stmt).all())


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
