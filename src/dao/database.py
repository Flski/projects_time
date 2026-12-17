from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import text
from security.settings import settings

POSTGRES_USER = settings.POSTGRES_USER
POSTGRES_PASSWORD = settings.POSTGRES_PASSWORD
POSTGRES_DB = settings.POSTGRES_DB

engine = create_async_engine(f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@postgres/{POSTGRES_DB}")
session_factory = async_sessionmaker(engine, expire_on_commit=False)

async def create_tables():
    import os
    dir_path = os.path.dirname(__file__)
    with open(os.path.join(dir_path, "init.sql"), "r", encoding="UTF-8") as file:
        script = file.read()
    for i in script.split(";"):
        i1 = i + ";"
        async with engine.begin() as conn:
            await conn.execute(text(i1))
