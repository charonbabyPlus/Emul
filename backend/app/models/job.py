from app.database.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import func, DateTime, Enum, Text, String
from typing import Annotated
from datetime import datetime
from app.models.enum import JobStatus

intpk = Annotated[int, mapped_column(primary_key=True)]


class JobsOrm(Base):
    __tablename__ = 'jobs'

    id: Mapped[intpk]
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.QUEUED)
    filename: Mapped[str] = mapped_column(String(255))
    language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    files: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stdout: Mapped[str | None] = mapped_column(nullable=True)
    stderr: Mapped[str | None] = mapped_column(nullable=True)
    exit_code: Mapped[int | None] = mapped_column(nullable=True)
