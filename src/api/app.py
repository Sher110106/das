from fastapi import FastAPI

from .routes import tasks_router, health_router


app = FastAPI(title="QA Agent API")

app.include_router(health_router)
app.include_router(tasks_router)
