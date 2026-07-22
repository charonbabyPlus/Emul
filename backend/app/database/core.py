from sqlalchemy import inspect, text
from app.database.database import Base, sync_engine
import app.models.job  # noqa: F401


def create_table():
    Base.metadata.create_all(sync_engine)
    _ensure_columns()


def _ensure_columns():
    insp = inspect(sync_engine)
    if not insp.has_table('jobs'):
        return
    cols = {c['name']: c for c in insp.get_columns('jobs')}

    with sync_engine.begin() as conn:
        if 'files' not in cols:
            conn.execute(text('ALTER TABLE jobs ADD COLUMN files TEXT'))
        if 'language' not in cols:
            conn.execute(text('ALTER TABLE jobs ADD COLUMN language VARCHAR(20)'))
        fcol = cols.get('filename')
        length = getattr(fcol['type'], 'length', None) if fcol else None
        if length is not None and length < 255:
            conn.execute(text('ALTER TABLE jobs ALTER COLUMN filename TYPE VARCHAR(255)'))
