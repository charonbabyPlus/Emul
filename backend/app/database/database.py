from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import create_engine, String
from sqlalchemy.orm import Session, DeclarativeBase
from app.database.config import settings
from typing import Annotated

sync_engine = create_engine(
    url = settings.DATABASE_URL_psycopg,
    echo = True,
    pool_size = 5,
    max_overflow = 10,
    
)

async_engine = create_async_engine(
    url = settings.DATABASE_URL_asyncpg,
    echo = True,
    pool_size = 5,
    max_overflow = 10,
)

session_factory = async_sessionmaker(async_engine, expire_on_commit=False)

str_30 = Annotated[str, 30]

class Base(DeclarativeBase):
    type_annotation_map = {
        str_30: String(30)
    }
