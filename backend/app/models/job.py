from app.database.database import Base, str_30
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import func, DateTime
from typing import Annotated
from datetime import datetime

intpk = Annotated[int, mapped_column(primary_key = True)]

class JobsOrm(Base):
    __tablename__ = 'jobs'

    id: Mapped[intpk]
    status: Mapped[str_30]
    filename: Mapped[str_30]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default = func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone = True), nullable = True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone = True), nullable = True)
    stdout: Mapped[str | None] = mapped_column(nullable = True)
    stderr: Mapped[str| None] = mapped_column(nullable = True)
    exit_code: Mapped[int| None] = mapped_column(nullable = True)
