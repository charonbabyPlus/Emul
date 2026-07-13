from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database.core import create_table
from app.api.jobs import router


@asynccontextmanager
async def lifespan(app=FastAPI):
    create_table()
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(router)