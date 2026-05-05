import json
import httpx
from celery import shared_task
from playwright.sync_api import sync_playwright

# Import database session and Task model
from app.database import SessionLocal
from app.models.task import Task


# This is the main Celery task that processes automation requests
# bind=True allows us to use self for retries
# max_retries=3 means it will retry up to 3 times on failure
@shared_task(bind=True, max_retries=3)
def process_automation_task(self, task_id: int):
    # Create a new database session for this task
    db = SessionLocal()
    
    try:
        # Get the task from the database by its ID
        task = db.query(Task).filter(Task.id == task_id).first()
        
        # If task doesn't exist, return error message
        if not task:
            return f"Task {task_id} not found"
        
        # Update the task status to "in_process" so the API knows it's working
        task.status = "in_process"
        db.commit()
        
        # Check what type of task this is and run the appropriate function
        if task.task_type == "scrape":
            # Run the web scraping function
            result = scrape_website(task.url)
        elif task.task_type == "form":
            # Parse the payload JSON and run the form submission
            payload = json.loads(task.payload) if task.payload else {}
            result = submit_form(task.url, payload)
        else:
            # Unknown task type, raise an error
            raise ValueError(f"Unknown task type: {task.task_type}")
        
        # Task completed successfully, update status
        task.status = "completed"
        # Store the result as JSON string in the database
        task.result = json.dumps(result)
        db.commit()
        
        # If webhook URL was provided, send a notification
        if task.webhook_url:
            send_webhook(task.webhook_url, task.id, "completed", result)
        
        # Return success message
        return f"Task {task_id} completed successfully"
    
    except Exception as e:
        # Something went wrong, handle the error
        task = db.query(Task).filter(Task.id == task_id).first()
        
        if task:
            # Increment the retry counter
            task.retry_count += 1
            
            # Check if we've exceeded max retries
            if task.retry_count >= task.max_retries:
                # Mark as failed
                task.status = "failed"
                task.error = str(e)
            else:
                # Reset to pending so it can be retried
                task.status = "pending"
            
            db.commit()
            
            # Send webhook notification if this was the final failure
            if task.retry_count >= task.max_retries and task.webhook_url:
                send_webhook(task.webhook_url, task.id, "failed", error=str(e))
        
        # Retry the task after 60 seconds (will raise Retry exception)
        raise self.retry(exc=e, countdown=60)
    
    finally:
        # Always close the database session
        db.close()


# Function to scrape a website and extract content
def scrape_website(url: str) -> dict:
    """Scrape website content"""
    
    # Use Playwright to open a browser (headless mode)
    with sync_playwright() as p:
        # Launch Chromium browser in headless mode
        browser = p.chromium.launch(headless=True)
        # Open a new page/tab
        page = browser.new_page()
        # Navigate to the URL
        page.goto(url)
        
        # Extract the page title
        title = page.title()
        # Extract all text content from the body
        text_content = page.inner_text("body")
        # Extract all links from the page
        links = page.eval_on_selector_all("a[href]", "[...links].map(link => link.href)")
        
        # Close the browser
        browser.close()
        
        # Return the extracted data
        return {
            "title": title,  # Page title
            "text_content": text_content[:500] + "..." if len(text_content) > 500 else text_content,  # First 500 chars
            "links_count": len(links),  # Total number of links
            "sample_links": links[:10]  # First 10 links as sample
        }


# Function to fill and submit a form
def submit_form(url: str, payload: dict) -> dict:
    """Submit form data"""
    
    # Use Playwright to automate form submission
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        
        # Fill each form field with the provided values
        for field, value in payload.items():
            # Try different selectors to find the input field
            selector = f"[name='{field}'], [id='{field}'], [data-testid='{field}']"
            if page.query_selector(selector):
                page.fill(selector, value)
        
        # Click the submit button
        page.click("input[type='submit'], button[type='submit']")
        # Wait for the page to finish loading
        page.wait_for_load_state("networkidle")
        
        # Get the result information
        result = {
            "success": True,
            "url": page.url,  # Final URL after submission
            "title": page.title()  # Page title after submission
        }
        
        browser.close()
        return result


# Function to send webhook notification to a URL
def send_webhook(url: str, task_id: int, status: str, result: dict = None, error: str = None):
    """Send webhook notification"""
    
    try:
        # Build the payload for the webhook
        data = {
            "task_id": task_id,
            "status": status
        }
        if result:
            data["result"] = result
        if error:
            data["error"] = error
        
        # Send POST request to the webhook URL
        httpx.post(url, json=data, timeout=10)
    
    except Exception as e:
        # Log the error if webhook fails
        print(f"Failed to send webhook: {e}")