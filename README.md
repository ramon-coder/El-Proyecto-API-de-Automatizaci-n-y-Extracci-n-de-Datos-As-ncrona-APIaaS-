# APIaaS - API de Automatización y Extracción de Datos Asíncrona

## Descripción

APIaaS es una solución escalable para automatización web y extracción de datos asíncrona. Convierte scripts de automatización (como aquellos hechos con Playwright) en un servicio web robusto que maneja tareas de larga duración sin bloquear las solicitudes HTTP.

## Arquitectura Técnica

El proyecto implementa un patrón de **colas de mensajes** para desacoplar el procesamiento de las solicitudes HTTP, evitando timeouts en tareas que toman tiempo (como abrir navegadores, navegar por sitios web y extraer datos).

### Stack Tecnológico

- **FastAPI**: Framework web rápido para la API
- **Celery**: Manejador de tareas asíncronas con Redis como broker
- **Playwright**: Automatización web moderna (soporta Chrome, Firefox y Safari)
- **SQLAlchemy**: ORM para acceso a bases de datos
- **Redis**: Broker de mensajes y backend de resultados para Celery
- **Docker**: Containerización y orquestación de servicios
- **SQLite**: Base de datos ligera para desarrollo (puede ser reemplazada por PostgreSQL/MySQL)

### Arquitectura de Componentes

1. **API Web**: FastAPI maneja las solicitudes HTTP de los clientes
2. **Cola de Mensajes**: Redis almacena las tareas pendientes
3. **Workers**: Procesos Celery que ejecutan las tareas de automatización
4. **Base de Datos**: Almacena el estado de las tareas y resultados
5. **Playwright**: Motor de automatización web que ejecuta los flujos
6. **Webhooks**: Notificaciones en tiempo real cuando las tareas se completan

## Características Clave

### 1. Lado Básico (Junior)
- **Endpoints CRUD**: Crear, leer, actualizar y eliminar tareas
- **Base de Datos**: Almacenamiento del estado de tareas (pendiente, en_proceso, completada, fallida)
- **Autenticación**: Protección con API Key

### 2. Lado Profesional (Pro)
- **Colas de Mensajes**: Redis + Celery para procesamiento asíncrono
- **Workers Escalables**: Múltiples instancias de workers para manejar carga
- **Webhooks**: Notificaciones push cuando las tareas terminan
- **Manejo de Reintentos**: 3 intentos antes de marcar una tarea como fallida
- **Dockerización**: Contenedores optimizados para ejecutar Playwright headless
- **Monitoreo**: Flower para monitorear el estado de las tareas Celery

## Instalación y Ejecución

### Requisitos Previo
- Docker y Docker Compose (para entorno de producción)
- Python 3.11+ (para desarrollo local)

### Desarrollo Local

1. Clona el repositorio
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Instala los navegadores de Playwright:
   ```bash
   playwright install --with-deps chromium
   ```
4. Inicia Redis (si no lo tienes instalado):
   ```bash
   # En Windows (usando Chocolatey)
   choco install redis-64
   redis-server

   # En macOS (usando Homebrew)
   brew install redis
   brew services start redis

   # En Linux
   sudo apt-get install redis-server
   sudo systemctl start redis
   ```
5. Inicia la API:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
6. Inicia el worker Celery en una terminal separada:
   ```bash
   celery -A app.worker.celery worker --loglevel=info
   ```
7. (Opcional) Inicia Flower para monitorear las tareas:
   ```bash
   celery -A app.worker.celery flower --port=5555
   ```

### Entorno Docker

1. Construye y levanta los servicios:
   ```bash
   docker-compose up --build
   ```
2. La API estará disponible en `http://localhost:8000`
3. Flower estará disponible en `http://localhost:5555`

## Uso de la API

### Autenticación

Todas las solicitudes deben incluir el encabezado `X-API-Key` con la clave API válida. Para desarrollo, usa `demo-api-key`.

### Endpoints

#### 1. Obtener Estado de Salud
```http
GET /health
```
Retorna el estado de la API y versión.

#### 2. Crear una Nueva Tarea
```http
POST /tasks/
Content-Type: application/json
X-API-Key: demo-api-key

{
  "task_type": "scrape",
  "url": "https://example.com",
  "payload": null,
  "webhook_url": "https://your-webhook-url.com"
}
```

**Parámetros:**
- `task_type`: Tipo de tarea (`scrape` para extracción o `form` para envío de formularios)
- `url`: URL objetivo
- `payload`: Datos para enviar en formularios (JSON stringificado)
- `webhook_url`: URL para recibir notificaciones cuando la tarea termine

**Respuesta:**
```json
{
  "id": 1,
  "task_type": "scrape",
  "url": "https://example.com",
  "payload": null,
  "status": "pending",
  "result": null,
  "error": null,
  "retry_count": 0,
  "max_retries": 3,
  "webhook_url": "https://your-webhook-url.com",
  "created_at": "2024-01-01T00:00:00",
  "updated_at": null
}
```

#### 3. Obtener Estado de una Tarea
```http
GET /tasks/{task_id}
X-API-Key: demo-api-key
```

#### 4. Obtener Todas las Tareas
```http
GET /tasks/
X-API-Key: demo-api-key
```

## Tipos de Tareas

### 1. Extracción de Datos (`scrape`)
- Navega a la URL especificada
- Extrae el título, contenido de texto y enlaces
- Limita el contenido de texto a 500 caracteres para evitar payloads demasiado grandes

### 2. Envío de Formularios (`form`)
- Navega a la URL especificada
- Llena el formulario con los datos del payload
- Envía el formulario y retorna el resultado

## Ejemplos

### Extracción de Datos
```python
import httpx

API_KEY = "demo-api-key"
BASE_URL = "http://localhost:8000"

response = httpx.post(
    f"{BASE_URL}/tasks/",
    headers={"X-API-Key": API_KEY},
    json={
        "task_type": "scrape",
        "url": "https://example.com"
    }
)

task = response.json()
print(f"Task created: {task['id']}")
```

### Envío de Formulario
```python
import httpx
import json

API_KEY = "demo-api-key"
BASE_URL = "http://localhost:8000"

response = httpx.post(
    f"{BASE_URL}/tasks/",
    headers={"X-API-Key": API_KEY},
    json={
        "task_type": "form",
        "url": "https://example.com/login",
        "payload": json.dumps({
            "username": "testuser",
            "password": "password123"
        })
    }
)

task = response.json()
print(f"Task created: {task['id']}")
```

## Manejo de Errores

Las tareas fallidas se reintentan hasta 3 veces con un intervalo de 60 segundos. Si todas las reintentos fallan, la tarea se marca como `failed`.

## Monitoreo

### Flower - Monitoreo de Celery
- Accede a `http://localhost:5555`
- Visualiza tareas en cola, en ejecución y completadas
- Verifica errores y resultados
- Monitorea el rendimiento de los workers

## Despliegue

### Variables de Entorno

Crea un archivo `.env` para configurar las variables:
```env
DATABASE_URL=sqlite:///./test.db
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=tu-clave-secreta-super-segura
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
PLAYWRIGHT_HEADLESS=True
```

### Escalabilidad

Para escalar el sistema:
1. Agrega más instancias de workers Celery
2. Usa Redis Cluster para manejar más carga
3. Conecta a una base de datos SQL escalable (PostgreSQL)
4. Usa un balanceador de carga para la API

## Pruebas

### Tests Automatizados

Ejecuta las pruebas con pytest:
```bash
pytest tests/test_api.py -v
```

### Interfaz de Pruebas Manuales

Se incluye una interfaz web interactiva para probar la API sin necesidad de herramientas externas:

1. Inicia la API: `uvicorn app.main:app --reload`
2. Abre en tu navegador: http://localhost:8000/test
3. Usa la interfaz para crear tareas y monitorear su estado

También puedes acceder a la interfaz desde: `static/test-interface.html`

### Métodos de Testing

| Método | URL | Descripción |
|--------|-----|-------------|
| Swagger UI | http://localhost:8000/docs | Documentación interactiva |
| Interfaz Web | http://localhost:8000/test | Interfaz para pruebas manuales |
| curl | Terminal | Llamadas HTTP desde consola |

## Contribuciones

1. Fork el repositorio
2. Crea una rama para tu función (`git checkout -b feature/nueva-funcion`)
3. Haz commit de tus cambios (`git commit -m "Agrega nueva función"`)
4. Push a la rama (`git push origin feature/nueva-funcion`)
5. Crea una Pull Request

## Licencia

MIT License - Ver archivo `LICENSE` para detalles

## Autor

[Tu Nombre] - [Tu Email]
