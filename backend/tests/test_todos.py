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


def list_items(client: TestClient, **params: object) -> list[dict]:
    response = client.get("/api/todos", params=params or None)
    assert response.status_code == 200, response.text
    return response.json()["items"]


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

    assert [item["id"] for item in list_items(client)] == [todo["id"]]


def test_create_rejects_blank_and_overlong_titles(client: TestClient) -> None:
    for payload in ({"title": ""}, {"title": "   "}, {"title": "x" * 201}, {}):
        response = client.post("/api/todos", json=payload)
        assert response.status_code == 422, payload

    assert list_items(client) == []


def test_filter_by_status_and_search(client: TestClient) -> None:
    alpha = create(client, "Alpha task")
    beta = create(client, "Beta task", completed=True)
    gamma = create(client, "Gamma task", completed=True)

    active = list_items(client, status="active")
    assert [item["id"] for item in active] == [alpha["id"]]

    completed = list_items(client, status="completed")
    assert {item["id"] for item in completed} == {beta["id"], gamma["id"]}

    found = list_items(client, q="beta")
    assert len(found) == 1
    assert found[0]["title"] == "Beta task"

    combined = list_items(client, status="active", q="beta")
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

    remaining = list_items(client)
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

    remaining = list_items(client)
    assert [item["title"] for item in remaining] == ["Active"]
    # Clearing again is a no-op.
    assert client.post("/api/todos/clear-completed").json() == {"deleted": 0}


def test_list_orders_active_before_completed(client: TestClient) -> None:
    create(client, "First active")
    create(client, "Completed", completed=True)
    create(client, "Second active")

    titles = [item["title"] for item in list_items(client)]
    assert titles == ["Second active", "First active", "Completed"]


def test_pagination_defaults_to_five_per_page(client: TestClient) -> None:
    for number in range(1, 13):
        create(client, f"Task {number}")

    first = client.get("/api/todos").json()
    assert first["page"] == 1
    assert first["page_size"] == 5
    assert first["total"] == 12
    assert first["pages"] == 3
    assert [item["title"] for item in first["items"]] == [
        "Task 12",
        "Task 11",
        "Task 10",
        "Task 9",
        "Task 8",
    ]

    second = client.get("/api/todos", params={"page": 2}).json()
    assert second["page"] == 2
    assert [item["title"] for item in second["items"]] == [
        "Task 7",
        "Task 6",
        "Task 5",
        "Task 4",
        "Task 3",
    ]

    third = client.get("/api/todos", params={"page": 3}).json()
    assert [item["title"] for item in third["items"]] == ["Task 2", "Task 1"]


def test_pagination_works_with_filters_and_custom_page_size(client: TestClient) -> None:
    for number in range(1, 8):
        create(client, f"Active {number}")
    for number in range(1, 5):
        create(client, f"Done {number}", completed=True)

    completed = client.get(
        "/api/todos", params={"status": "completed", "page": 2, "page_size": 3}
    ).json()
    assert completed["total"] == 4
    assert completed["pages"] == 2
    assert completed["page_size"] == 3
    assert len(completed["items"]) == 1
    assert completed["items"][0]["completed"] is True

    active = client.get(
        "/api/todos", params={"status": "active", "page": 2, "page_size": 4}
    ).json()
    assert active["total"] == 7
    assert active["pages"] == 2
    assert len(active["items"]) == 3

    matching = client.get("/api/todos", params={"q": "Done"}).json()
    assert matching["total"] == 4

    # A page beyond the end is empty but still reports the true counters.
    beyond = client.get("/api/todos", params={"page": 99}).json()
    assert beyond["items"] == []
    assert beyond["total"] == 11
    assert beyond["pages"] == 3


def test_pagination_empty_list_and_invalid_params(client: TestClient) -> None:
    assert client.get("/api/todos").json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 5,
        "pages": 0,
    }

    for params in ({"page": 0}, {"page": "x"}, {"page_size": 0}, {"page_size": 101}):
        assert client.get("/api/todos", params=params).status_code == 422, params
