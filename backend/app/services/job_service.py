import json
from datetime import datetime, timezone
from app.models.enum import JobStatus
from app.models.job import JobsOrm
from sqlalchemy import select


class JobService:

    @staticmethod
    async def create_job(session, entrypoint, files, language):
        obj = JobsOrm(
            status=JobStatus.QUEUED,
            filename=entrypoint,
            files=json.dumps(files),
            language=language,
        )
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return obj

    @staticmethod
    async def get_all_jobs(session):
        query = select(JobsOrm).order_by(JobsOrm.id.desc())
        result = await session.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_job(session, id):
        return await session.get(JobsOrm, id)

    @staticmethod
    async def mark_running(session, job_id):
        job = await session.get(JobsOrm, job_id)
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)
        await session.commit()

    @staticmethod
    async def save_result(session, job_id, stdout, stderr, exit_code, failed):
        job = await session.get(JobsOrm, job_id)
        job.status = JobStatus.FAILED if failed else JobStatus.FINISHED
        job.stdout = stdout
        job.stderr = stderr
        job.exit_code = exit_code
        job.finished_at = datetime.now(timezone.utc)
        await session.commit()
