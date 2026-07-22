from arq.connections import RedisSettings
from app.database.config import settings
from app.services.job_runner import process_job


async def run_job(ctx, job_id: int, job_dir: str, names: list[str]):
    await process_job(job_id, job_dir, names)


class WorkerSettings:
    functions = [run_job]
    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)
    max_jobs = settings.MAX_CONCURRENT_JOBS
    job_timeout = settings.BUILD_TIMEOUT_SEC + settings.RUN_TIMEOUT_SEC + 60
