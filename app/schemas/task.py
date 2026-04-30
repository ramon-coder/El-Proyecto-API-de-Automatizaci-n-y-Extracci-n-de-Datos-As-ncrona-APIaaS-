from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class TaskCreate(BaseModel):
    task_type: str = Field(..., description="Type of task: 'scrape' or 'form'")
    url: str = Field(..., description="Target URL for automation")
    payload: Optional[str] = Field(None, description="Payload data for form submission")
    webhook_url: Optional[str] = Field(None, description="Webhook URL for notification")


class TaskResponse(BaseModel):
    id: int
    task_type: str
    url: str
    payload: Optional[str]
    status: str
    result: Optional[str]
    error: Optional[str]
    retry_count: int
    max_retries: int
    webhook_url: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class TaskStatusUpdate(BaseModel):
    status: str
    result: Optional[str] = None
    error: Optional[str] = None
    retry_count: int = 0


class TaskStatus(BaseModel):
    id: int
    status: str
    result: Optional[str]
    error: Optional[str]
    retry_count: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True
