from pathlib import Path
from app.database.database import session_factory
from app.services.job_service import JobService
from app.services.docker_runner import run_in_container, prepare
from app.services.languages import detect


async def process_job(job_id: int, job_dir: str, names: list[str]):
    async with session_factory() as session:
        await JobService.mark_running(session, job_id)

    plan = detect(names)
    if plan is None:
        await _fail(job_id, 'Не удалось определить язык проекта')
        return

    jd = Path(job_dir)

    if plan.build_cmd:
        try:
            prep = await prepare(job_id, jd, plan)
        except Exception as e:
            await _fail(job_id, f'Ошибка подготовки окружения: {e}')
            return
        if not prep['ok']:
            await _fail(job_id, 'Ошибка сборки/установки зависимостей:\n' + prep['log'])
            return

    try:
        result = await run_in_container(job_id, jd, plan)
    except Exception as e:
        await _fail(job_id, f'Ошибка запуска контейнера: {e}')
        return

    failed = result['timed_out'] or result['exit_code'] != 0
    async with session_factory() as session:
        await JobService.save_result(
            session, job_id,
            stdout=result['stdout'],
            stderr=result['stderr'],
            exit_code=result['exit_code'],
            failed=failed,
        )


async def _fail(job_id: int, message: str):
    async with session_factory() as session:
        await JobService.save_result(
            session, job_id,
            stdout='', stderr=message, exit_code=None, failed=True,
        )
