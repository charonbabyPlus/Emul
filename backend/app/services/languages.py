import shlex
from dataclasses import dataclass, field
from app.database.config import settings

CPP_EXTS = ('.cpp', '.cc', '.cxx')


@dataclass
class Plan:
    language: str
    image: str
    entrypoint: str
    run_cmd: list
    run_env: dict = field(default_factory=dict)
    build_cmd: list | None = None
    build_env: dict | None = None
    build_network: bool = False


def _basename(name: str) -> str:
    return name.rsplit('/', 1)[-1]


def _sources(names: list[str], exts: tuple) -> list[str]:
    return [n for n in names if n.endswith(exts)]


def _quote_sources(sources: list[str]) -> str:
    return ' '.join(shlex.quote(f'/app/{n}') for n in sources)


def _prefer(names: list[str], wanted: str, exts: tuple) -> str:
    if wanted in names:
        return wanted
    same = [n for n in names if _basename(n) == wanted]
    if len(same) == 1:
        return same[0]
    src = _sources(names, exts)
    return src[0] if src else wanted


def _python_entry(names: list[str]) -> str | None:
    if 'main.py' in names:
        return 'main.py'
    mains = [n for n in names if _basename(n) == 'main.py']
    if len(mains) == 1:
        return mains[0]
    py = [n for n in names if n.endswith('.py')]
    if len(py) == 1:
        return py[0]
    return None


def _python(names: list[str], entry: str) -> Plan:
    run_env = {
        'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONUNBUFFERED': '1',
        'PYTHONPATH': '/app/.deps',
    }
    build_cmd = None
    build_env = None
    build_network = False
    if 'requirements.txt' in names:
        build_cmd = [
            'pip', 'install', '--no-cache-dir',
            '--target', '/app/.deps', '-r', '/app/requirements.txt',
        ]
        build_env = {
            'HOME': '/tmp',
            'PIP_NO_CACHE_DIR': '1',
            'PIP_DISABLE_PIP_VERSION_CHECK': '1',
        }
        build_network = True
    return Plan(
        language='python',
        image=settings.DOCKER_IMAGE,
        entrypoint=entry,
        run_cmd=['python', f'/app/{entry}'],
        run_env=run_env,
        build_cmd=build_cmd,
        build_env=build_env,
        build_network=build_network,
    )


def _c(names: list[str]) -> Plan:
    srcs = _quote_sources(_sources(names, ('.c',)))
    return Plan(
        language='c',
        image=settings.IMAGE_GCC,
        entrypoint=_prefer(names, 'main.c', ('.c',)),
        build_cmd=['sh', '-c', f'gcc -O2 -std=c17 {srcs} -o /app/app'],
        build_network=False,
        run_cmd=['/app/app'],
    )


def _cpp(names: list[str]) -> Plan:
    srcs = _quote_sources(_sources(names, CPP_EXTS + ('.c',)))
    return Plan(
        language='cpp',
        image=settings.IMAGE_GCC,
        entrypoint=_prefer(names, 'main.cpp', CPP_EXTS),
        build_cmd=['sh', '-c', f'g++ -O2 -std=c++17 {srcs} -o /app/app'],
        build_network=False,
        run_cmd=['/app/app'],
    )


def _rust_single(names: list[str]) -> Plan:
    entry = _prefer(names, 'main.rs', ('.rs',))
    return Plan(
        language='rust',
        image=settings.IMAGE_RUST,
        entrypoint=entry,
        build_cmd=['sh', '-c', f'rustc -O {shlex.quote("/app/" + entry)} -o /app/app'],
        build_network=False,
        run_cmd=['/app/app'],
    )


def _rust_cargo(names: list[str]) -> Plan:
    entry = 'src/main.rs' if 'src/main.rs' in names else 'Cargo.toml'
    find_bin = 'find /app/target/release -maxdepth 1 -type f -perm -u+x ! -name "*.d"'
    return Plan(
        language='rust',
        image=settings.IMAGE_RUST,
        entrypoint=entry,
        build_cmd=['sh', '-c', 'cd /app && cargo build --release'],
        build_env={'HOME': '/tmp', 'CARGO_HOME': '/tmp/cargo'},
        build_network=True,
        run_cmd=['sh', '-c', f'exec "$({find_bin} | head -n1)"'],
    )


def _go(names: list[str], mod: bool) -> Plan:
    entry = _prefer(names, 'main.go', ('.go',))
    build = (
        'cd /app && { test -f go.mod || go mod init emulapp >/dev/null 2>&1; } '
        '&& go build -o /app/app .'
    )
    return Plan(
        language='go',
        image=settings.IMAGE_GO,
        entrypoint=entry if not mod else ('main.go' if 'main.go' in names else 'go.mod'),
        build_cmd=['sh', '-c', build],
        build_env={
            'HOME': '/tmp',
            'GOCACHE': '/tmp/gocache',
            'GOMODCACHE': '/tmp/gomod',
            'GOFLAGS': '-mod=mod',
        },
        build_network=mod,
        run_cmd=['/app/app'],
    )


def detect(names: list[str]) -> Plan | None:
    if 'Cargo.toml' in names:
        return _rust_cargo(names)
    if 'go.mod' in names:
        return _go(names, mod=True)
    if any(n.endswith('.rs') for n in names):
        return _rust_single(names)
    if any(n.endswith('.go') for n in names):
        return _go(names, mod=False)
    if any(n.endswith(CPP_EXTS) for n in names):
        return _cpp(names)
    if any(n.endswith('.c') for n in names):
        return _c(names)
    entry = _python_entry(names)
    if entry:
        return _python(names, entry)
    return None
