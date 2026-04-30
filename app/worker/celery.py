import os
from celery import Celery

from app.config import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

celery = Celery('app')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
celery.config_from_object('app.config:Settings', namespace='CELERY')

# Load task modules from all registered Django apps.
celery.autodiscover_tasks()


@celery.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
