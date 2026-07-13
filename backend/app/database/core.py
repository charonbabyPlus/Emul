from app.database.database import Base, async_engine, sync_engine, session_factory

def create_table():
    Base.metadata.drop_all(sync_engine)
    Base.metadata.create_all(sync_engine)

create_table()