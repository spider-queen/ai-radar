import time


def test_database_initialization_creates_tables(client):
    del client
    from sqlalchemy import inspect

    from backend.app.db.init_db import init_db
    from backend.app.db.session import get_engine

    init_db()
    engine = get_engine()
    table_names = set(inspect(engine).get_table_names())
    assert "research_tasks" in table_names
    assert "research_reports" in table_names
    assert "research_task_events" in table_names


def test_create_task_returns_task_id(client):
    response = client.post(
        "/api/v1/research/tasks",
        json={"topic": "AI Agent trends", "time_range": "7d"},
    )
    assert response.status_code == 202
    payload = response.json()
    assert payload["task_id"]
    assert payload["status"] == "pending"


def test_get_task_status(client):
    create_response = client.post(
        "/api/v1/research/tasks",
        json={"topic": "OpenAI latest updates", "time_range": "7d"},
    )
    task_id = create_response.json()["task_id"]

    status_response = client.get(f"/api/v1/research/tasks/{task_id}")
    assert status_response.status_code == 200
    payload = status_response.json()
    assert payload["task_id"] == task_id
    assert payload["topic"] == "OpenAI latest updates"
    assert payload["status"] in {"pending", "running", "completed"}


def test_list_recent_tasks(client):
    client.post(
        "/api/v1/research/tasks",
        json={"topic": "Topic one", "time_range": "24h"},
    )
    client.post(
        "/api/v1/research/tasks",
        json={"topic": "Topic two", "time_range": "7d"},
    )

    response = client.get("/api/v1/research/tasks")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) >= 2
    assert payload[0]["topic"] in {"Topic one", "Topic two"}


def test_list_tasks_supports_status_and_keyword_filters(client):
    client.post(
        "/api/v1/research/tasks",
        json={"topic": "Agent memory roundup", "time_range": "7d"},
    )
    client.post(
        "/api/v1/research/tasks",
        json={"topic": "OpenAI platform digest", "time_range": "7d"},
    )

    completed_response = client.get("/api/v1/research/tasks", params={"status": "completed", "limit": 10})
    assert completed_response.status_code == 200
    completed_payload = completed_response.json()
    assert completed_payload
    assert all(item["status"] == "completed" for item in completed_payload)

    keyword_response = client.get("/api/v1/research/tasks", params={"keyword": "OpenAI", "limit": 10})
    assert keyword_response.status_code == 200
    keyword_payload = keyword_response.json()
    assert keyword_payload
    assert all("OpenAI" in item["topic"] for item in keyword_payload)


def test_get_report_for_completed_task(client):
    create_response = client.post(
        "/api/v1/research/tasks",
        json={"topic": "AI product launches", "time_range": "7d"},
    )
    task_id = create_response.json()["task_id"]

    report_response = None
    for _ in range(10):
        status_response = client.get(f"/api/v1/research/tasks/{task_id}")
        assert status_response.status_code == 200
        if status_response.json()["status"] == "completed":
            report_response = client.get(f"/api/v1/research/tasks/{task_id}/report")
            if report_response.status_code == 200:
                break
        time.sleep(0.1)

    assert report_response is not None
    assert report_response.status_code == 200
    payload = report_response.json()
    assert payload["task_id"] == task_id
    assert payload["title"]
    assert payload["markdown_report"]


def test_events_are_written_and_queryable(client):
    create_response = client.post(
        "/api/v1/research/tasks",
        json={"topic": "AI evaluation tooling", "time_range": "7d"},
    )
    task_id = create_response.json()["task_id"]

    events_response = None
    for _ in range(10):
        events_response = client.get(f"/api/v1/research/tasks/{task_id}/events")
        assert events_response.status_code == 200
        payload = events_response.json()
        if len(payload) >= 4:
            break
        time.sleep(0.1)

    assert events_response is not None
    events = events_response.json()
    event_types = {item["event_type"] for item in events}
    stages = {item["stage"] for item in events if item["stage"] is not None}
    assert "started" in event_types or "info" in event_types
    assert "planner" in stages
    assert "writer" in stages
