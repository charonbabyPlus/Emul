from enum import Enum
from app.models.job import JobsOrm
from sqlalchemy import select 

class JobStatus(Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    FINISHED = "FINISHED"
    FAILED = "FAILED"

class JobService:
     
    @staticmethod
    async def create_job(session, filename):
        obj = JobsOrm(
            status = JobStatus.QUEUED,
            filename = filename
        )
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return obj 

    @staticmethod
    async def get_all_jobs(session):
        query = select(JobsOrm)
        result = await session.execute(query)
        jobs = result.scalars().all()
        return jobs