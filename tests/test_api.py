import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.models.task import Task

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_test.db"

engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

API_KEY = "demo-api-key"
HEADERS = {"X-API-Key": API_KEY}


@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def clean_tasks(db_session):
    db_session.query(Task).delete()
    db_session.commit()


class TestHealthEndpoint:
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "APIaaS"


class TestRootEndpoint:
    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "endpoints" in data


class TestTestInterface:
    def test_test_interface_exists(self):
        response = client.get("/test")
        assert response.status_code == 200


class TestAuthentication:
    def test_missing_api_key(self):
        response = client.post("/tasks/", json={"task_type": "scrape", "url": "https://example.com"})
        assert response.status_code == 403

    def test_invalid_api_key(self):
        response = client.post(
            "/tasks/",
            json={"task_type": "scrape", "url": "https://example.com"},
            headers={"X-API-Key": "invalid-key"}
        )
        assert response.status_code == 403

    def test_valid_api_key(self):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            response = client.post(
                "/tasks/",
                json={"task_type": "scrape", "url": "https://example.com"},
                headers=HEADERS
            )
            assert response.status_code == 200


class TestTaskCreation:
    def test_create_scrape_task(self, clean_tasks):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            task_data = {
                "task_type": "scrape",
                "url": "https://example.com"
            }
            response = client.post("/tasks/", json=task_data, headers=HEADERS)
            
            assert response.status_code == 200
            data = response.json()
            assert "id" in data
            assert data["task_type"] == "scrape"
            assert data["url"] == "https://example.com"
            assert data["status"] == "pending"

    def test_create_form_task(self, clean_tasks):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            import json
            task_data = {
                "task_type": "form",
                "url": "https://example.com/login",
                "payload": json.dumps({"username": "test", "password": "pass"})
            }
            response = client.post("/tasks/", json=task_data, headers=HEADERS)
            
            assert response.status_code == 200
            data = response.json()
            assert data["task_type"] == "form"
            assert data["payload"] == task_data["payload"]

    def test_create_task_with_webhook(self, clean_tasks):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            task_data = {
                "task_type": "scrape",
                "url": "https://example.com",
                "webhook_url": "https://webhook.example.com"
            }
            response = client.post("/tasks/", json=task_data, headers=HEADERS)
            
            assert response.status_code == 200
            data = response.json()
            assert data["webhook_url"] == "https://webhook.example.com"


class TestTaskStatus:
    def test_get_task_status(self, clean_tasks):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            create_response = client.post(
                "/tasks/",
                json={"task_type": "scrape", "url": "https://example.com"},
                headers=HEADERS
            )
            task_id = create_response.json()["id"]
            
            response = client.get(f"/tasks/{task_id}", headers=HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == task_id
            assert "status" in data

    def test_get_nonexistent_task(self):
        response = client.get("/tasks/999999", headers=HEADERS)
        assert response.status_code == 404


class TestTaskListing:
    def test_get_all_tasks(self, clean_tasks):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            client.post(
                "/tasks/",
                json={"task_type": "scrape", "url": "https://example.com"},
                headers=HEADERS
            )
            
            response = client.get("/tasks/", headers=HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert len(data) >= 1

    def test_get_tasks_with_pagination(self, clean_tasks):
        with patch('app.api.tasks.process_automation_task.delay') as mock_delay:
            mock_delay.return_value = MagicMock()
            for i in range(5):
                client.post(
                    "/tasks/",
                    json={"task_type": "scrape", "url": f"https://example{i}.com"},
                    headers=HEADERS
                )
            
            response = client.get("/tasks/?skip=0&limit=2", headers=HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert len(data) <= 2


class TestValidation:
    def test_missing_task_type(self, clean_tasks):
        response = client.post(
            "/tasks/",
            json={"url": "https://example.com"},
            headers=HEADERS
        )
        assert response.status_code == 422

    def test_missing_url(self, clean_tasks):
        response = client.post(
            "/tasks/",
            json={"task_type": "scrape"},
            headers=HEADERS
        )
        assert response.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])