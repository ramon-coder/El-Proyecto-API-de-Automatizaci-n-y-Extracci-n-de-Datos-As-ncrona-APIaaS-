from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskResponse, TaskStatus
from app.core.security import verify_api_key
from app.worker.tasks import process_automation_task

router = APIRouter()


@router.post("/tasks/", response_model=TaskResponse, dependencies=[Depends(verify_api_key)])
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Create a new automation task"""
    db_task = Task(
        task_type=task.task_type,
        url=task.url,
        payload=task.payload,
        webhook_url=task.webhook_url,
        api_key="demo-api-key"
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)

    # Queue task for processing
    process_automation_task.delay(db_task.id)

    return db_task


@router.get("/tasks/{task_id}", response_model=TaskStatus, dependencies=[Depends(verify_api_key)])
def get_task_status(task_id: int, db: Session = Depends(get_db)):
    """Get the status of a task"""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks/", response_model=list[TaskStatus], dependencies=[Depends(verify_api_key)])
def get_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all tasks (with pagination)"""
    tasks = db.query(Task).offset(skip).limit(limit).all()
    return tasks
