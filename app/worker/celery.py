from celery import Celery

from app.config import settings

celery = Celery('app')

# Celery configuration
celery.conf.update(
    broker_url=settings.CELERY_BROKER_URL,
    result_backend=settings.CELERY_RESULT_BACKEND,
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
)

# Autodiscover tasks from all registered apps
celery.autodiscover_tasks(['app.worker.tasks'])
