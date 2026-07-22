from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks, Request
from app.database.database import session_factory
from app.database.config import settings
from app.services.job_service import JobService
from app.services.job_runner import process_job
from app.services.languages import detect
from app.schemas.schemas import JobResponse

router = APIRouter(prefix='/jobs')


async def _dispatch(request: Request, background_tasks: BackgroundTasks, job_id, job_dir, names):
    pool = getattr(request.app.state, 'arq', None)
    if pool is not None:
        await pool.enqueue_job('run_job', job_id, job_dir, names)
    else:
        background_tasks.add_task(process_job, job_id, job_dir, names)


def _safe_relpath(raw: str) -> str | None:
    parts = [p for p in raw.replace('\\', '/').split('/') if p not in ('', '.')]
    if not parts or any(p == '..' for p in parts):
        return None
    return '/'.join(parts)


@router.post('/', response_model=JobResponse, summary='Загрузить и запустить проект')
async def create_job(
    request: Request,
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(status_code=400, detail='Не загружено ни одного файла')

    saved: list[tuple[str, bytes]] = []
    total = 0
    for f in files:
        name = _safe_relpath(f.filename or '')
        if not name:
            raise HTTPException(status_code=400, detail=f'Недопустимое имя файла: {f.filename!r}')
        content = await f.read()
        total += len(content)
        if total > settings.MAX_SCRIPT_BYTES:
            raise HTTPException(status_code=413, detail='Суммарный размер файлов слишком большой')
        saved.append((name, content))

    names = [n for n, _ in saved]
    if len(names) != len(set(names)):
        raise HTTPException(status_code=400, detail='Имена файлов не должны повторяться')

    plan = detect(names)
    if plan is None:
        raise HTTPException(
            status_code=400,
            detail='Не удалось определить язык проекта (нужен .py/.c/.cpp/.rs/.go или main-файл)',
        )
    if len(plan.entrypoint) > 255:
        raise HTTPException(status_code=400, detail='Слишком длинный путь главного файла (макс. 255)')

    async with session_factory() as session:
        job = await JobService.create_job(session, plan.entrypoint, names, plan.language)

    job_dir = settings.storage_path / str(job.id)
    for name, content in saved:
        dest = job_dir / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)

    await _dispatch(request, background_tasks, job.id, str(job_dir), names)
    return job


@router.get('/', response_model=list[JobResponse], summary='Получить все работы')
async def get_all_jobs():
    async with session_factory() as session:
        return await JobService.get_all_jobs(session)


@router.get('/{id}', response_model=JobResponse, summary='Получить работу по id')
async def get_job(id: int):
    async with session_factory() as session:
        job = await JobService.get_job(session, id)
        if job is None:
            raise HTTPException(status_code=404, detail='Item not found')
        return job
