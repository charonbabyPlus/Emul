import asyncio
import os
from pathlib import Path
from app.database.config import settings
from app.services.languages import Plan


def _env_flags(env: dict | None) -> list[str]:
    flags = []
    for key, value in (env or {}).items():
        flags += ['-e', f'{key}={value}']
    return flags


def build_run_command(job_id: int, job_dir: Path, plan: Plan) -> list[str]:
    cmd = [
        'docker', 'run', '--rm',
        '--name', f'emul_job_{job_id}',
        '--network', 'none',
        '--memory', settings.MEM_LIMIT,
        '--memory-swap', settings.MEM_LIMIT,
        '--cpus', settings.CPU_LIMIT,
        '--pids-limit', str(settings.PIDS_LIMIT),
        '--read-only',
        '--tmpfs', '/tmp:rw,size=16m',
        '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges',
        '--user', '65534:65534',
    ]
    cmd += _env_flags(plan.run_env)
    cmd += ['-v', f'{job_dir}:/app:ro', '--workdir', '/app', plan.image]
    cmd += plan.run_cmd
    return cmd


def build_prepare_command(job_id: int, job_dir: Path, plan: Plan) -> list[str]:
    cmd = [
        'docker', 'run', '--rm',
        '--name', f'emul_build_{job_id}',
        '--memory', settings.BUILD_MEM_LIMIT,
        '--memory-swap', settings.BUILD_MEM_LIMIT,
        '--cpus', settings.CPU_LIMIT,
        '--pids-limit', str(settings.PIDS_LIMIT),
        '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges',
        '--user', f'{os.getuid()}:{os.getgid()}',
        '--tmpfs', '/tmp:rw,size=256m',
    ]
    if not plan.build_network:
        cmd += ['--network', 'none']
    cmd += _env_flags(plan.build_env)
    cmd += ['-v', f'{job_dir}:/app:rw', '--workdir', '/app', plan.image]
    cmd += plan.build_cmd
    return cmd


async def ensure_image(image: str) -> None:
    inspect = await asyncio.create_subprocess_exec(
        'docker', 'image', 'inspect', image,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    if await inspect.wait() == 0:
        return

    last_err = ''
    for attempt in range(settings.IMAGE_PULL_RETRIES):
        pull = await asyncio.create_subprocess_exec(
            'docker', 'pull', image,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, err = await pull.communicate()
        if pull.returncode == 0:
            return
        last_err = err.decode('utf-8', errors='replace')[:300]
        if attempt < settings.IMAGE_PULL_RETRIES - 1:
            await asyncio.sleep(settings.IMAGE_PULL_BACKOFF_SEC)

    raise RuntimeError(f'не удалось скачать образ {image} после нескольких попыток: {last_err}')


def _decode(data: bytes) -> str:
    limit = settings.OUTPUT_LIMIT_BYTES
    text = data[:limit].decode('utf-8', errors='replace')
    if len(data) > limit:
        text += '\n...[вывод обрезан]'
    return text


async def prepare(job_id: int, job_dir: Path, plan: Plan) -> dict:
    if not plan.build_cmd:
        return {'ok': True, 'log': ''}

    await ensure_image(plan.image)
    container_name = f'emul_build_{job_id}'
    proc = await asyncio.create_subprocess_exec(
        *build_prepare_command(job_id, job_dir, plan),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=settings.BUILD_TIMEOUT_SEC
        )
    except asyncio.TimeoutError:
        await _kill(container_name)
        proc.kill()
        return {'ok': False, 'log': f'[сборка превысила лимит {settings.BUILD_TIMEOUT_SEC}s]'}

    log = _decode(stderr).strip() or _decode(stdout).strip()
    return {'ok': proc.returncode == 0, 'log': log}


async def run_in_container(job_id: int, job_dir: Path, plan: Plan) -> dict:
    await ensure_image(plan.image)
    container_name = f'emul_job_{job_id}'
    proc = await asyncio.create_subprocess_exec(
        *build_run_command(job_id, job_dir, plan),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=settings.RUN_TIMEOUT_SEC
        )
        exit_code = proc.returncode
        timed_out = False
    except asyncio.TimeoutError:
        await _kill(container_name)
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=5)
        except asyncio.TimeoutError:
            proc.kill()
            stdout, stderr = b'', b''
        exit_code = None
        timed_out = True

    stderr_text = _decode(stderr)
    if timed_out:
        note = f'[превышен лимит времени {settings.RUN_TIMEOUT_SEC}s — контейнер остановлен]'
        stderr_text = (stderr_text + '\n' + note).strip()

    return {
        'stdout': _decode(stdout),
        'stderr': stderr_text,
        'exit_code': exit_code,
        'timed_out': timed_out,
    }


async def _kill(container_name: str) -> None:
    kill = await asyncio.create_subprocess_exec(
        'docker', 'kill', container_name,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await kill.wait()
