from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
from contextlib import asynccontextmanager
from api.routers import routers
from dao.database import create_tables

@asynccontextmanager
async def lifespan(app: FastAPI):
  await create_tables()
  yield

app = FastAPI(title="projects_time", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(routers)
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "templates", "static")))

if __name__ == "__main__":
  uvicorn.run("main:app", host="0.0.0.0", port=8000)

