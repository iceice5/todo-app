"""API behaviour tests for the Todo endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def create(client: TestClient, title: str, completed: bool = False) -> dict:
    response = client.post("/api/todos", json={"title": title})
    assert response.status_code == 201, response.text
    todo = response.json()
    if completed:
        response = client.patch(f"/api/todos/{todo['id']}", json={"completed": True})
        assert response.status_code == 200, response.text
        todo = response.json()
    return todo


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_and_list_todo(client: TestClient) -> None:
    response = client.post("/api/todos", json={"title": "  Buy milk  "})
    assert response.status_code == 201
    todo = response.json()
    assert todo["title"] == "Buy milk"
    assert todo["completed"] is False
    assert todo["id"] > 0
    # Timestamps are serialized with an explicit UTC offset.
    assert todo["created_at"].endswith("+00:00")

    listed = client.get("/api/todos")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [todo["id"]]


def test_create_rejects_blank_and_overlong_titles(client: TestClient) -> None:
    for payload in ({"title": ""}, {"title": "   "}, {"title": "x" * 201}, {}):
        response = client.post("/api/todos", json=payload)
        assert response.status_code == 422, payload

    assert client.get("/api/todos").json() == []


def test_filter_by_status_and_search(client: TestClient) -> None:
    alpha = create(client, "Alpha task")
    beta = create(client, "Beta task", completed=True)
    gamma = create(client, "Gamma task", completed=True)

    active = client.get("/api/todos", params={"status": "active"}).json()
    assert [item["id"] for item in active] == [alpha["id"]]

    completed = client.get("/api/todos", params={"status": "completed"}).json()
    assert {item["id"] for item in completed} == {beta["id"], gamma["id"]}

    found = client.get("/api/todos", params={"q": "beta"}).json()
    assert len(found) == 1
    assert found[0]["title"] == "Beta task"

    combined = client.get("/api/todos", params={"status": "active", "q": "beta"}).json()
    assert combined == []


def test_update_title_and_completion(client: TestClient) -> None:
    todo = create(client, "Draft the README")

    renamed = client.patch(f"/api/todos/{todo['id']}", json={"title": "  Ship the app "})
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Ship the app"
    assert renamed.json()["completed"] is False

    completed = client.patch(f"/api/todos/{todo['id']}", json={"completed": True})
    assert completed.status_code == 200
    assert completed.json()["completed"] is True

    # Explicit nulls are ignored rather than corrupting data.
    unchanged = client.patch(f"/api/todos/{todo['id']}", json={"title": None})
    assert unchanged.status_code == 200
    assert unchanged.json()["title"] == "Ship the app"

    invalid = client.patch(f"/api/todos/{todo['id']}", json={"title": "  "})
    assert invalid.status_code == 422


def test_update_and_delete_missing_todo(client: TestClient) -> None:
    assert client.patch("/api/todos/999", json={"completed": True}).status_code == 404
    assert client.delete("/api/todos/999").status_code == 404
    assert client.get("/api/todos/999").status_code == 404


def test_get_single_todo_and_reject_invalid_filter(client: TestClient) -> None:
    todo = create(client, "Read a chapter")

    response = client.get(f"/api/todos/{todo['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "Read a chapter"

    invalid = client.get("/api/todos", params={"status": "archived"})
    assert invalid.status_code == 422


def test_delete_todo(client: TestClient) -> None:
    keep = create(client, "Keep me")
    remove = create(client, "Remove me")

    response = client.delete(f"/api/todos/{remove['id']}")
    assert response.status_code == 204
    assert response.content == b""

    remaining = client.get("/api/todos").json()
    assert [item["id"] for item in remaining] == [keep["id"]]


def test_stats(client: TestClient) -> None:
    assert client.get("/api/todos/stats").json() == {
        "total": 0,
        "active": 0,
        "completed": 0,
    }

    create(client, "One")
    create(client, "Two")
    create(client, "Three", completed=True)

    assert client.get("/api/todos/stats").json() == {
        "total": 3,
        "active": 2,
        "completed": 1,
    }


def test_clear_completed(client: TestClient) -> None:
    create(client, "Active")
    create(client, "Done one", completed=True)
    create(client, "Done two", completed=True)

    response = client.post("/api/todos/clear-completed")
    assert response.status_code == 200
    assert response.json() == {"deleted": 2}

    remaining = client.get("/api/todos").json()
    assert [item["title"] for item in remaining] == ["Active"]
    # Clearing again is a no-op.
    assert client.post("/api/todos/clear-completed").json() == {"deleted": 0}


def test_list_orders_active_before_completed(client: TestClient) -> None:
    create(client, "First active")
    create(client, "Completed", completed=True)
    create(client, "Second active")

    titles = [item["title"] for item in client.get("/api/todos").json()]
    assert titles == ["Second active", "First active", "Completed"]
