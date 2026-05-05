from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func

# Import the Base class from our database module
from app.database import Base


# Task model - represents a row in the tasks table
class Task(Base):
    # Table name in the database
    __tablename__ = "tasks"
    
    # Primary key - unique ID for each task, auto-incremented
    id = Column(Integer, primary_key=True, index=True)
    
    # Type of task: "scrape" or "form"
    task_type = Column(String(50), index=True, nullable=False)
    
    # URL to scrape or submit form to
    url = Column(String(500), index=True, nullable=False)
    
    # Optional payload data for form submissions
    payload = Column(Text, nullable=True)
    
    # Status: "pending", "in_process", "completed", or "failed"
    status = Column(String(20), index=True, default="pending")
    
    # Result data after task completion (stored as JSON string)
    result = Column(Text, nullable=True)
    
    # Error message if task failed
    error = Column(Text, nullable=True)
    
    # Current retry count
    retry_count = Column(Integer, default=0)
    
    # Maximum number of retries allowed
    max_retries = Column(Integer, default=3)
    
    # Webhook URL for notifications (optional)
    webhook_url = Column(String(500), nullable=True)
    
    # API key for tracking which user created the task
    api_key = Column(String(100), index=True, nullable=False)
    
    # Timestamp when task was created
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Timestamp when task was last updated
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())