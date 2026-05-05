from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

# Import the database connection helper
from app.database import get_db
# Import the Task model from the models folder
from app.models.task import Task
# Import the Pydantic schemas for validation
from app.schemas.task import TaskCreate, TaskResponse, TaskStatus
# Import the security function to verify API key
from app.core.security import verify_api_key
# Import the Celery task for background processing
from app.worker.tasks import process_automation_task

# Create the router object to define our API endpoints
router = APIRouter()


# This is the POST endpoint for creating a new task
# The path is /tasks/ and it needs authentication with API key
@router.post("/tasks/", response_model=TaskResponse, dependencies=[Depends(verify_api_key)])
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Create a new automation task"""
    
    # Create a new Task object with the data from the request
    db_task = Task(
        task_type=task.task_type,  # The type can be "scrape" or "form"
        url=task.url,  # The URL to scrape or submit form to
        payload=task.payload,  # Optional payload for form submission
        webhook_url=task.webhook_url,  # Optional webhook for notifications
        api_key="demo-api-key"  # Hardcoded API key for demo purposes
    )
    
    # Add the task to the database session
    db.add(db_task)
    # Commit the changes to the database
    db.commit()
    # Refresh the object to get the ID that was auto-generated
    db.refresh(db_task)
    
    # Queue the task for background processing with Celery
    # The .delay() method sends it to the message queue (Redis)
    process_automation_task.delay(db_task.id)
    
    # Return the created task as the response
    return db_task


# This is the GET endpoint to check status of a single task
# Path parameter: task_id (integer)
@router.get("/tasks/{task_id}", response_model=TaskStatus, dependencies=[Depends(verify_api_key)])
def get_task_status(task_id: int, db: Session = Depends(get_db)):
    """Get the status of a task"""
    
    # Query the database for the task with the given ID
    task = db.query(Task).filter(Task.id == task_id).first()
    
    # If task doesn't exist, return 404 error
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Return the task status info
    return task


# This is the GET endpoint to list all tasks
# Supports pagination with skip and limit parameters
@router.get("/tasks/", response_model=list[TaskStatus], dependencies=[Depends(verify_api_key)])
def get_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all tasks (with pagination)"""
    
    # Query all tasks with pagination
    tasks = db.query(Task).offset(skip).limit(limit).all()
    
    # Return the list of tasks
    return tasks