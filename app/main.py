from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.tasks import router as tasks_router
from app.database import engine
from app.models.task import Base

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="APIaaS - Web Automation & Data Extraction API",
    description="Asynchronous API for web automation and data extraction using Playwright and Celery",
    version="1.0.0"
)

# Allow CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tasks_router)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "APIaaS - Web Automation & Data Extraction API",
        "version": "1.0.0",
        "endpoints": {
            "tasks": "/tasks/",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "APIaaS",
        "version": "1.0.0"
    }
