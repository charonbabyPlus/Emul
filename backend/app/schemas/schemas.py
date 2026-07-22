import json
from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator
from app.models.enum import JobStatus


class JobCreate(BaseModel):
    filename: str


class JobResponse(BaseModel):
    id: int
    filename: str
    language: str | None = None
    files: list[str] = []
    status: JobStatus
    created_at: datetime | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    stdout: str | None = None
    stderr: str | None = None
    exit_code: int | None = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator('files', mode='before')
    @classmethod
    def _parse_files(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (ValueError, TypeError):
                return []
        return v or []
