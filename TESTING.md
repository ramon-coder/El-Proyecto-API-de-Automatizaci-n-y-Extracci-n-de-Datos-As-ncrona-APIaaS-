# Testing Guide - APIaaS

## Overview

This document provides comprehensive instructions for testing the APIaaS project, including manual testing, automated tests, and interactive interface usage.

## Quick Start

### 1. Start the Services

```bash
# Using Docker (recommended)
docker-compose up --build

# Or locally:
# Terminal 1: Redis
redis-server

# Terminal 2: API
uvicorn app.main:app --reload

# Terminal 3: Celery Worker
celery -A app.worker.celery worker --loglevel=info
```

### 2. Access Points

| Service | URL | Description |
|---------|-----|-------------|
| API | http://localhost:8000 | Main API endpoint |
| Docs | http://localhost:8000/docs | Swagger UI |
| Health | http://localhost:8000/health | Health check |
| Flower | http://localhost:5555 | Celery monitoring |

## Manual Testing Methods

### 1. Swagger UI (Fastest)

1. Open http://localhost:8000/docs
2. Click "Authorize" and enter: `demo-api-key`
3. Use any endpoint directly from the browser

### 2. curl Commands

```bash
# Health check
curl http://localhost:8000/health

# Create a scrape task
curl -X POST http://localhost:8000/tasks/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: demo-api-key" \
  -d '{"task_type":"scrape","url":"https://example.com"}'

# Create a form task
curl -X POST http://localhost:8000/tasks/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: demo-api-key" \
  -d '{"task_type":"form","url":"https://example.com","payload":"{\"field\":\"value\"}"}'

# Get task status
curl http://localhost:8000/tasks/1 \
  -H "X-API-Key: demo-api-key"

# List all tasks
curl http://localhost:8000/tasks/ \
  -H "X-API-Key: demo-api-key"
```

### 3. Interactive Web Interface

A simple HTML interface is included at `static/test-interface.html`:

1. Open the file in your browser
2. Enter the API URL and API key
3. Create tasks and monitor their status visually

### 4. Python Client

```python
import httpx

BASE_URL = "http://localhost:8000"
API_KEY = "demo-api-key"
HEADERS = {"X-API-Key": API_KEY}

# Create a scraping task
response = httpx.post(
    f"{BASE_URL}/tasks/",
    headers=HEADERS,
    json={
        "task_type": "scrape",
        "url": "https://example.com",
        "webhook_url": None
    }
)
task = response.json()
print(f"Task ID: {task['id']}")

# Check status
status = httpx.get(f"{BASE_URL}/tasks/{task['id']}", headers=HEADERS).json()
print(f"Status: {status['status']}")
```

### 5. Automated Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_api.py::test_create_task -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## Test Scenarios

### Scenario 1: Basic Scraping Task

1. Create task: `POST /tasks/` with `task_type: scrape`, `url: https://example.com`
2. Wait 10-30 seconds for worker to process
3. Check status: `GET /tasks/{id}` should return `completed` or `in_process`
4. Verify result contains `title`, `text_content`, `links_count`

### Scenario 2: Form Submission Task

1. Create task: `POST /tasks/` with `task_type: form`, `url`, and `payload`
2. Worker will fill and submit the form
3. Check result for `success` status

### Scenario 3: Error Handling

1. Create task with invalid URL
2. Task should retry up to 3 times
3. Eventually status should be `failed` with error message

### Scenario 4: Webhook Notifications

1. Create task with `webhook_url` parameter
2. When task completes/fails, webhook will receive POST with task info

## API Reference for Testing

### Authentication

All endpoints require `X-API-Key` header. Use `demo-api-key` for testing.

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root endpoint with API info |
| GET | `/health` | Health check (no auth required) |
| POST | `/tasks/` | Create new task |
| GET | `/tasks/{id}` | Get task status |
| GET | `/tasks/` | List tasks (paginated) |

### Task Status Values

- `pending` - Task is queued
- `in_process` - Worker is processing
- `completed` - Task finished successfully
- `failed` - Task failed after retries

## Troubleshooting

### Common Issues

1. **Tasks stuck in pending**
   - Ensure Celery worker is running
   - Check Redis connection

2. **Playwright errors**
   - Run `playwright install --with-deps chromium`
   - Check if running in headless-compatible environment

3. **Database errors**
   - Delete `test.db` and restart
   - Check file permissions

### Check Services

```bash
# Check Redis
redis-cli ping

# Check Celery workers
celery -A app.worker.celery inspect active

# View logs
docker-compose logs -f web
docker-compose logs -f worker
```