import json
import httpx
from celery import shared_task
from playwright.sync_api import sync_playwright

from app.database import SessionLocal
from app.models.task import Task


@shared_task(bind=True, max_retries=3)
def process_automation_task(self, task_id: int):
    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return f"Task {task_id} not found"

        # Update task status to in progress
        task.status = "in_process"
        db.commit()

        # Execute automation based on task type
        if task.task_type == "scrape":
            result = scrape_website(task.url)
        elif task.task_type == "form":
            payload = json.loads(task.payload) if task.payload else {}
            result = submit_form(task.url, payload)
        else:
            raise ValueError(f"Unknown task type: {task.task_type}")

        # Update task status to completed
        task.status = "completed"
        task.result = json.dumps(result)
        db.commit()

        # Send webhook notification if provided
        if task.webhook_url:
            send_webhook(task.webhook_url, task.id, "completed", result)

        return f"Task {task_id} completed successfully"

    except Exception as e:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.retry_count += 1
            if task.retry_count >= task.max_retries:
                task.status = "failed"
                task.error = str(e)
            else:
                task.status = "pending"
            db.commit()

            if task.retry_count >= task.max_retries and task.webhook_url:
                send_webhook(task.webhook_url, task.id, "failed", error=str(e))

        raise self.retry(exc=e, countdown=60)  # Retry after 60 seconds
    finally:
        db.close()


def scrape_website(url: str) -> dict:
    """Scrape website content"""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        
        # Extract basic information
        title = page.title()
        text_content = page.inner_text("body")
        links = page.eval_on_selector_all("a[href]", "[...links].map(link => link.href)")
        
        browser.close()
        
        return {
            "title": title,
            "text_content": text_content[:500] + "..." if len(text_content) > 500 else text_content,
            "links_count": len(links),
            "sample_links": links[:10]
        }


def submit_form(url: str, payload: dict) -> dict:
    """Submit form data"""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        
        # Fill and submit form
        for field, value in payload.items():
            selector = f"[name='{field}'], [id='{field}'], [data-testid='{field}']"
            if page.query_selector(selector):
                page.fill(selector, value)
        
        # Submit form
        page.click("input[type='submit'], button[type='submit']")
        page.wait_for_load_state("networkidle")
        
        # Get result
        result = {
            "success": True,
            "url": page.url,
            "title": page.title()
        }
        
        browser.close()
        
        return result


def send_webhook(url: str, task_id: int, status: str, result: dict = None, error: str = None):
    """Send webhook notification"""
    try:
        data = {
            "task_id": task_id,
            "status": status
        }
        if result:
            data["result"] = result
        if error:
            data["error"] = error
            
        httpx.post(url, json=data, timeout=10)
    except Exception as e:
        print(f"Failed to send webhook: {e}")
