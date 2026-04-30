import pytest
import httpx


BASE_URL = "http://localhost:8000"
API_KEY = "demo-api-key"
HEADERS = {"X-API-Key": API_KEY}


def test_health_check():
    """Test health check endpoint"""
    with httpx.Client() as client:
        response = client.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "APIaaS"


def test_create_task():
    """Test creating a new task"""
    with httpx.Client() as client:
        task_data = {
            "task_type": "scrape",
            "url": "https://example.com",
            "payload": None,
            "webhook_url": None
        }
        
        response = client.post(f"{BASE_URL}/tasks/", json=task_data, headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert "id" in data
        assert data["task_type"] == "scrape"
        assert data["url"] == "https://example.com"
        assert data["status"] == "pending"
        
        return data["id"]


def test_get_task_status():
    """Test getting task status"""
    task_id = test_create_task()
    
    with httpx.Client() as client:
        response = client.get(f"{BASE_URL}/tasks/{task_id}", headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == task_id
        assert "status" in data
        assert "created_at" in data


def test_get_tasks():
    """Test getting all tasks"""
    with httpx.Client() as client:
        response = client.get(f"{BASE_URL}/tasks/", headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
