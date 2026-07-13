from fastapi import APIRouter
from app.database.database import session_factory
from app.services.job_service import JobService
from app.schemas.schemas import JobCreate

router = APIRouter(prefix='/jobs')

@router.post('/')
async def create_job(job: JobCreate):
    async with session_factory() as session:
        obj = await JobService.create_job(
            session,
            job.filename
        )
    return obj

@router.get('/', summary='Получить все работы')
async def get_all_jobs():
    async with session_factory() as session:
        return await JobService.get_all_jobs(session)