# Emul — платформа для хостинга и запуска мини-скриптов

> Свой мини-Heroku: веб-приложение, куда пользователь загружает свой код (Python, C, C++, Rust, Go),
> а система автоматически собирает и запускает его в изолированном Docker-контейнере с лимитами
> ресурсов и возвращает результат.

---

## Оглавление

1. [Что это за проект](#1-что-это-за-проект)
2. [Возможности](#2-возможности)
3. [Технологический стек](#3-технологический-стек)
4. [Архитектура](#4-архитектура)
5. [Структура проекта](#5-структура-проекта)
6. [Как это работает: полный путь запроса](#6-как-это-работает-полный-путь-запроса)
7. [Backend подробно](#7-backend-подробно)
8. [Frontend подробно](#8-frontend-подробно)
9. [Безопасность и изоляция](#9-безопасность-и-изоляция)
10. [Поддержка языков](#10-поддержка-языков)
11. [Запуск проекта](#11-запуск-проекта)
12. [Справочник конфигурации](#12-справочник-конфигурации)
13. [Тестовые проекты](#13-тестовые-проекты)
14. [Устранение неполадок](#14-устранение-неполадок)
15. [Ограничения и планы развития](#15-ограничения-и-планы-развития)

---

## 1. Что это за проект

**Emul** — это учебная реализация «платформы как сервиса» (PaaS) в миниатюре, по духу похожая на
Heroku, Replit или онлайн-компиляторы. Пользователь через браузер загружает файл или целый проект,
а платформа:

1. принимает файлы и сохраняет их на сервере;
2. автоматически определяет язык программирования;
3. при необходимости устанавливает зависимости или компилирует код;
4. запускает программу в **изолированном контейнере** с жёсткими лимитами (память, CPU, время,
   без доступа к сети);
5. перехватывает `stdout`, `stderr` и код возврата и показывает их пользователю.

Главная идея — **безопасно выполнять чужой, потенциально вредоносный код** на своём сервере.
Именно поэтому в основе лежит контейнерная изоляция Docker с большим набором ограничений.

Проект решает три класса задач одновременно:

- **Frontend (React/TypeScript)** — форма загрузки с drag-and-drop, дерево файлов, показ результата,
  история запусков.
- **Backend (Python/FastAPI)** — приём файлов, определение языка, генерация Docker-команд,
  оркестрация, очередь задач, хранение в БД.
- **Linux/Docker** — изоляция процессов, лимиты ресурсов, разделение фаз сборки и запуска.

---

## 2. Возможности

| Возможность | Описание |
|-------------|----------|
| Загрузка нескольких файлов | Проект может состоять из многих файлов, а не одного скрипта |
| Загрузка папок | Drag-and-drop целой папки с сохранением структуры подпапок |
| Автоопределение языка | Python, C, C++, Rust, Go — по расширениям и маркер-файлам |
| Установка зависимостей | `requirements.txt` для Python, `Cargo.toml`/`go.mod` для Rust/Go |
| Компиляция | C/C++/Rust/Go собираются перед запуском; ошибки компиляции показываются |
| Изоляция | `--network none`, `--read-only`, `--cap-drop ALL`, запуск от `nobody` |
| Лимиты ресурсов | Память, CPU, число процессов, время выполнения, размер вывода |
| Очередь задач | Асинхронная обработка через arq + Redis, ограничение параллелизма |
| История запусков | Список всех работ с фильтром по статусу, повторный просмотр результата |
| Живой статус | Поллинг статуса `QUEUED → RUNNING → FINISHED/FAILED` |

---

## 3. Технологический стек

**Backend:**
- Python 3.12, FastAPI — веб-фреймворк и REST API
- SQLAlchemy 2.0 (async) + asyncpg — ORM и драйвер PostgreSQL
- Pydantic / pydantic-settings — валидация и конфигурация
- arq + Redis — очередь фоновых задач
- Docker CLI — запуск контейнеров (через `asyncio.create_subprocess_exec`)

**Frontend:**
- React 19 + TypeScript
- Vite — сборщик и dev-сервер
- Нативный `fetch`, без сторонних HTTP-библиотек

**Инфраструктура:**
- Docker + docker-compose (postgres, redis, backend, worker, frontend)
- PostgreSQL 16, Redis 7, Nginx (раздача собранного фронта)

---

## 4. Архитектура

```
┌─────────────┐      HTTP/JSON       ┌──────────────────┐
│   Frontend  │ ───────────────────► │   Backend (API)  │
│  React/TS   │ ◄─────────────────── │     FastAPI      │
│  :8080/5173 │   поллинг статуса    │      :8000       │
└─────────────┘                      └────────┬─────────┘
                                              │ enqueue_job
                                    ┌─────────▼─────────┐
                          ┌────────►│      Redis        │
                          │         │   очередь задач   │
                          │         └─────────┬─────────┘
                          │                   │ забирает задачу
                    ┌─────┴──────┐   ┌─────────▼─────────┐
                    │ PostgreSQL │◄──┤   Worker (arq)    │
                    │  метаданные│   │  process_job()    │
                    │    работ   │   └─────────┬─────────┘
                    └────────────┘             │ docker run
                                     ┌──────────▼──────────┐
                                     │  Изолированный      │
                                     │  контейнер          │
                                     │  (build → run)      │
                                     └─────────────────────┘
```

Компоненты:

- **Frontend** отправляет файлы на API и опрашивает статус работы.
- **Backend (API)** сохраняет файлы, создаёт запись в БД, кладёт задачу в очередь.
- **Redis** хранит очередь задач.
- **Worker** забирает задачу, вызывает `process_job`, который генерирует и выполняет `docker run`.
- **PostgreSQL** хранит метаданные работ (статус, вывод, код возврата, список файлов).
- **Изолированный контейнер** — там непосредственно собирается и запускается код пользователя.

Ключевое архитектурное решение — **разделение API и воркера**. API отвечает быстро (создал запись,
поставил в очередь), а тяжёлая работа (скачивание образов, компиляция, запуск) идёт в фоне. Это
позволяет ограничивать параллелизм и переживать всплески нагрузки.

---

## 5. Структура проекта

```
Emul/
├── docker-compose.yml          # весь стек одной командой
├── .env / .env.example         # переменные для compose (БД)
├── README.md                   # этот файл
│
├── backend/
│   ├── Dockerfile              # образ API и воркера (+ статичный docker CLI)
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # точка входа FastAPI, lifespan, CORS, пул Redis
│       ├── worker.py           # настройки arq-воркера
│       ├── api/
│       │   └── jobs.py         # REST-эндпоинты /jobs
│       ├── database/
│       │   ├── config.py       # настройки (pydantic-settings)
│       │   ├── database.py     # движки SQLAlchemy, session_factory
│       │   └── core.py         # создание таблиц + авто-миграция
│       ├── models/
│       │   ├── job.py          # ORM-модель JobsOrm
│       │   └── enum.py         # JobStatus
│       ├── schemas/
│       │   └── schemas.py      # Pydantic-схемы ответов
│       └── services/
│           ├── languages.py    # определение языка + план сборки/запуска
│           ├── docker_runner.py# генерация docker-команд, фазы build/run
│           ├── job_runner.py   # оркестрация жизненного цикла работы
│           └── job_service.py  # операции с БД
│
├── frontend/
│   ├── Dockerfile              # сборка Vite + раздача через nginx
│   └── src/
│       ├── App.tsx             # корневой компонент, связывает всё
│       ├── api.ts              # клиент REST API + типы
│       ├── collectFiles.ts     # сбор файлов (input + drag-drop)
│       ├── languages.ts        # зеркальное определение языка на клиенте
│       └── components/
│           ├── JobRunner.tsx   # форма загрузки
│           ├── JobResult.tsx   # показ результата (грузит job по id)
│           ├── History.tsx     # список прошлых запусков
│           └── FileTree.tsx    # дерево файлов
│
└── test/                       # готовые тестовые проекты на 5 языках
```

---

## 6. Как это работает: полный путь запроса

Разберём, что происходит от нажатия «Запустить» до появления результата.

```
1. Пользователь выбирает файлы  ──► collectFiles.ts собирает {file, path}
2. POST /jobs/ (multipart)       ──► api/jobs.py: валидация, сохранение на диск
3. detect(names)                 ──► languages.py: определяет язык и план
4. JobService.create_job         ──► запись в БД со статусом QUEUED
5. enqueue_job('run_job', ...)   ──► задача в Redis
6. Worker забирает задачу        ──► process_job(job_id, job_dir, names)
7. mark_running                  ──► статус RUNNING
8. prepare() [если нужно]        ──► docker run: pip install / компиляция
9. run_in_container()            ──► docker run: запуск, перехват вывода
10. save_result                  ──► статус FINISHED/FAILED, stdout/stderr
11. Frontend опрашивает GET /jobs/{id} ──► показывает результат
```

Каждый шаг подробно разобран ниже.

---

## 7. Backend подробно

### 7.1 Конфигурация

Все настройки собраны в одном классе `Settings` на базе `pydantic-settings`. Значения читаются из
переменных окружения или файла `.env`, а для секций без обязательных полей заданы дефолты.

```python
# backend/app/database/config.py
class Settings(BaseSettings):
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASS: str
    DB_NAME: str

    DOCKER_IMAGE: str = "python:3.12-slim"
    IMAGE_GCC: str = "gcc:13"
    IMAGE_RUST: str = "rust:1-slim"
    IMAGE_GO: str = "golang:1"

    REDIS_URL: str = "redis://localhost:6379"
    MAX_CONCURRENT_JOBS: int = 4

    RUN_TIMEOUT_SEC: int = 10
    BUILD_TIMEOUT_SEC: int = 180
    MEM_LIMIT: str = "128m"
    BUILD_MEM_LIMIT: str = "1g"
    CPU_LIMIT: str = "0.5"
    PIDS_LIMIT: int = 64
    OUTPUT_LIMIT_BYTES: int = 64 * 1024
    MAX_SCRIPT_BYTES: int = 1024 * 1024
    STORAGE_DIR: str = "storage/jobs"
```

Важная деталь — **имена образов вынесены в настройки**. Если Docker Hub недоступен, их можно
переопределить на зеркало через `.env`, не меняя код:

```
IMAGE_RUST=mirror.example.com/library/rust:1-slim
```

Свойство `storage_path` превращает относительный путь в абсолютный, привязанный к корню backend:

```python
    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        return p if p.is_absolute() else BASE_DIR / p
```

### 7.2 База данных и модель

Модель `JobsOrm` описывает одну работу. `filename` хранит точку входа, `files` — JSON-список всех
файлов проекта, а `language` — распознанный язык.

```python
# backend/app/models/job.py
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
```

Статус работы — перечисление:

```python
# backend/app/models/enum.py
class JobStatus(Enum):
    QUEUED = "QUEUED"      # создана, ждёт в очереди
    RUNNING = "RUNNING"    # выполняется
    FINISHED = "FINISHED"  # завершилась успешно (exit code 0)
    FAILED = "FAILED"      # ошибка сборки/выполнения/таймаут
```

Поскольку в проекте нет Alembic, таблицы создаются при старте, а недостающие колонки добавляются
**лёгкой авто-миграцией** — это позволяет развивать модель, не теряя данные:

```python
# backend/app/database/core.py
def _ensure_columns():
    insp = inspect(sync_engine)
    if not insp.has_table('jobs'):
        return
    cols = {c['name']: c for c in insp.get_columns('jobs')}

    with sync_engine.begin() as conn:
        if 'files' not in cols:
            conn.execute(text('ALTER TABLE jobs ADD COLUMN files TEXT'))
        if 'language' not in cols:
            conn.execute(text('ALTER TABLE jobs ADD COLUMN language VARCHAR(20)'))
        fcol = cols.get('filename')
        length = getattr(fcol['type'], 'length', None) if fcol else None
        if length is not None and length < 255:
            conn.execute(text('ALTER TABLE jobs ALTER COLUMN filename TYPE VARCHAR(255)'))
```

### 7.3 Определение языка

Это «мозг» мультиязычной поддержки. Функция `detect` по списку имён файлов определяет язык и
возвращает **план** — объект `Plan`, где собрано всё, что нужно для сборки и запуска: образ, команда
компиляции, команда запуска, переменные окружения и признак «нужна ли сеть при сборке».

```python
# backend/app/services/languages.py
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
```

Само определение идёт по приоритету — сначала маркер-файлы (`Cargo.toml`, `go.mod`), затем
расширения:

```python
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
```

Для C-проекта план выглядит так — все `.c`-файлы компилируются одной командой в бинарник `/app/app`:

```python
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
```

Имена файлов приходят от пользователя, поэтому при подстановке в shell-команду они экранируются
через `shlex.quote` — защита от инъекций:

```python
def _quote_sources(sources: list[str]) -> str:
    return ' '.join(shlex.quote(f'/app/{n}') for n in sources)
```

Для Python «сборка» — это установка зависимостей (если есть `requirements.txt`), а «запуск» — вызов
интерпретатора. Обратите внимание на `PYTHONPATH=/app/.deps` — туда ставятся зависимости:

```python
def _python(names: list[str], entry: str) -> Plan:
    run_env = {
        'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONUNBUFFERED': '1',
        'PYTHONPATH': '/app/.deps',
    }
    build_cmd = None
    if 'requirements.txt' in names:
        build_cmd = ['pip', 'install', '--no-cache-dir',
                     '--target', '/app/.deps', '-r', '/app/requirements.txt']
        # ... build_env, build_network=True
    return Plan(language='python', image=settings.DOCKER_IMAGE, entrypoint=entry,
                run_cmd=['python', f'/app/{entry}'], run_env=run_env, build_cmd=build_cmd, ...)
```

### 7.4 Изоляция и запуск в Docker

Это сердце безопасности. Функция `build_run_command` генерирует команду `docker run` с максимально
жёсткими ограничениями:

```python
# backend/app/services/docker_runner.py
def build_run_command(job_id: int, job_dir: Path, plan: Plan) -> list[str]:
    cmd = [
        'docker', 'run', '--rm',
        '--name', f'emul_job_{job_id}',
        '--network', 'none',                    # нет доступа к сети
        '--memory', settings.MEM_LIMIT,         # лимит RAM (128m)
        '--memory-swap', settings.MEM_LIMIT,    # запрет использовать swap сверх лимита
        '--cpus', settings.CPU_LIMIT,           # доля CPU (0.5)
        '--pids-limit', str(settings.PIDS_LIMIT), # макс. число процессов (защита от fork-бомбы)
        '--read-only',                          # корневая ФС только для чтения
        '--tmpfs', '/tmp:rw,size=16m',          # writable /tmp в памяти, ограниченный
        '--cap-drop', 'ALL',                    # снять все Linux capabilities
        '--security-opt', 'no-new-privileges',  # запрет повышения привилегий
        '--user', '65534:65534',                # запуск от nobody, не root
    ]
    cmd += _env_flags(plan.run_env)
    cmd += ['-v', f'{job_dir}:/app:ro', '--workdir', '/app', plan.image]  # проект монтируется на чтение
    cmd += plan.run_cmd
    return cmd
```

Каждый флаг закрывает конкретный вектор атаки — подробнее в разделе [Безопасность](#9-безопасность-и-изоляция).

Запуск и перехват вывода реализованы асинхронно. Особое внимание — **таймауту**: если программа
работает дольше лимита, контейнер убивается принудительно (`docker kill`), а не просто отключается
клиент:

```python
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
        await _kill(container_name)          # убиваем сам контейнер
        # ... дочитываем буферы, помечаем timed_out=True
```

Вывод обрезается по размеру, чтобы программа не могла завалить сервер гигабайтом текста:

```python
def _decode(data: bytes) -> str:
    limit = settings.OUTPUT_LIMIT_BYTES
    text = data[:limit].decode('utf-8', errors='replace')
    if len(data) > limit:
        text += '\n...[вывод обрезан]'
    return text
```

### 7.5 Двухфазность: сборка → запуск

Ключевая идея мультиязычности — **две фазы**, устроенные симметрично:

| | Фаза сборки (`prepare`) | Фаза запуска (`run_in_container`) |
|-|-------------------------|-----------------------------------|
| Что делает | `pip install` / компиляция | выполняет программу/бинарник |
| ФС проекта | монтируется **на запись** (`:rw`) | монтируется **на чтение** (`:ro`) |
| Сеть | иногда нужна (pip, cargo, go mod) | **всегда выключена** |
| Пользователь | uid хоста (чтобы файлы были доступны) | `nobody` (65534) |
| Память | больше (`BUILD_MEM_LIMIT`, 1g) | меньше (`MEM_LIMIT`, 128m) |
| Таймаут | `BUILD_TIMEOUT_SEC` (180s) | `RUN_TIMEOUT_SEC` (10s) |

Команда сборки отличается тем, что сеть даётся только если она реально нужна (`build_network`):

```python
def build_prepare_command(job_id: int, job_dir: Path, plan: Plan) -> list[str]:
    cmd = [
        'docker', 'run', '--rm',
        '--name', f'emul_build_{job_id}',
        '--memory', settings.BUILD_MEM_LIMIT,
        # ... лимиты ...
        '--user', f'{os.getuid()}:{os.getgid()}',   # файлы будут принадлежать хосту
        '--tmpfs', '/tmp:rw,size=256m',
    ]
    if not plan.build_network:
        cmd += ['--network', 'none']              # сеть только если нужна
    cmd += _env_flags(plan.build_env)
    cmd += ['-v', f'{job_dir}:/app:rw', '--workdir', '/app', plan.image]
    cmd += plan.build_cmd
    return cmd
```

Скачивание образа вынесено в `ensure_image` и **не считается временем выполнения**. Плюс добавлены
повторы — разовые сетевые сбои при `docker pull` самовосстанавливаются:

```python
async def ensure_image(image: str) -> None:
    # если образ уже локально — выходим
    inspect = await asyncio.create_subprocess_exec('docker', 'image', 'inspect', image, ...)
    if await inspect.wait() == 0:
        return
    last_err = ''
    for attempt in range(settings.IMAGE_PULL_RETRIES):
        pull = await asyncio.create_subprocess_exec('docker', 'pull', image, ...)
        _, err = await pull.communicate()
        if pull.returncode == 0:
            return
        last_err = err.decode('utf-8', errors='replace')[:300]
        if attempt < settings.IMAGE_PULL_RETRIES - 1:
            await asyncio.sleep(settings.IMAGE_PULL_BACKOFF_SEC)
    raise RuntimeError(f'не удалось скачать образ {image} ...: {last_err}')
```

### 7.6 Оркестрация жизненного цикла

`process_job` связывает всё вместе: помечает работу выполняющейся, при необходимости собирает,
запускает и сохраняет результат. Любая ошибка на любом этапе аккуратно превращается в статус
`FAILED` с понятным сообщением:

```python
# backend/app/services/job_runner.py
async def process_job(job_id: int, job_dir: str, names: list[str]):
    async with session_factory() as session:
        await JobService.mark_running(session, job_id)

    plan = detect(names)
    if plan is None:
        await _fail(job_id, 'Не удалось определить язык проекта')
        return

    jd = Path(job_dir)

    if plan.build_cmd:                                   # фаза сборки
        try:
            prep = await prepare(job_id, jd, plan)
        except Exception as e:
            await _fail(job_id, f'Ошибка подготовки окружения: {e}')
            return
        if not prep['ok']:
            await _fail(job_id, 'Ошибка сборки/установки зависимостей:\n' + prep['log'])
            return

    try:                                                 # фаза запуска
        result = await run_in_container(job_id, jd, plan)
    except Exception as e:
        await _fail(job_id, f'Ошибка запуска контейнера: {e}')
        return

    failed = result['timed_out'] or result['exit_code'] != 0
    async with session_factory() as session:
        await JobService.save_result(session, job_id, stdout=result['stdout'],
            stderr=result['stderr'], exit_code=result['exit_code'], failed=failed)
```

### 7.7 Очередь задач

Чтобы платформа выдерживала нагрузку и не запускала бесконечно много контейнеров одновременно,
задачи проходят через очередь **arq** (asyncio-native, на Redis). Воркер описывается минимально:

```python
# backend/app/worker.py
class WorkerSettings:
    functions = [run_job]
    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)
    max_jobs = settings.MAX_CONCURRENT_JOBS          # не больше 4 задач параллельно
    job_timeout = settings.BUILD_TIMEOUT_SEC + settings.RUN_TIMEOUT_SEC + 60
```

Пул Redis создаётся при старте приложения и закрывается при остановке. Если Redis недоступен,
приложение не падает — включается **мягкий фолбэк**:

```python
# backend/app/main.py
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_table()
    try:
        app.state.arq = await create_pool(RedisSettings.from_dsn(settings.REDIS_URL))
    except Exception:
        app.state.arq = None          # Redis нет — будем выполнять в фоне процесса
    yield
    if app.state.arq is not None:
        await app.state.arq.close()
```

Диспетчер выбирает путь: очередь при наличии пула, иначе `BackgroundTasks` самого FastAPI. Это
удобно для локальной разработки без Redis:

```python
# backend/app/api/jobs.py
async def _dispatch(request, background_tasks, job_id, job_dir, names):
    pool = getattr(request.app.state, 'arq', None)
    if pool is not None:
        await pool.enqueue_job('run_job', job_id, job_dir, names)
    else:
        background_tasks.add_task(process_job, job_id, job_dir, names)
```

### 7.8 API

Все эндпоинты собраны в одном роутере с префиксом `/jobs`.

| Метод | Путь | Назначение |
|-------|------|------------|
| `POST` | `/jobs/` | Загрузить файлы и запустить проект |
| `GET` | `/jobs/` | Список всех работ (новейшие вперёд) — для истории |
| `GET` | `/jobs/{id}` | Одна работа — для поллинга статуса и результата |

Самый важный — `POST /jobs/`. Он валидирует файлы, определяет язык, сохраняет всё на диск и ставит
в очередь. Отдельно стоит защита от **path traversal**: имя файла нормализуется, а `..` и абсолютные
пути отвергаются:

```python
def _safe_relpath(raw: str) -> str | None:
    parts = [p for p in raw.replace('\\', '/').split('/') if p not in ('', '.')]
    if not parts or any(p == '..' for p in parts):
        return None
    return '/'.join(parts)
```

Полный обработчик загрузки:

```python
@router.post('/', response_model=JobResponse, summary='Загрузить и запустить проект')
async def create_job(request: Request, background_tasks: BackgroundTasks,
                     files: list[UploadFile] = File(...)):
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
    plan = detect(names)
    if plan is None:
        raise HTTPException(status_code=400, detail='Не удалось определить язык проекта ...')

    async with session_factory() as session:
        job = await JobService.create_job(session, plan.entrypoint, names, plan.language)

    job_dir = settings.storage_path / str(job.id)          # storage/jobs/<id>/
    for name, content in saved:
        dest = job_dir / name
        dest.parent.mkdir(parents=True, exist_ok=True)     # воссоздаём подпапки
        dest.write_bytes(content)

    await _dispatch(request, background_tasks, job.id, str(job_dir), names)
    return job
```

Ответ описан Pydantic-схемой. Поле `files` хранится в БД как JSON-строка, но наружу отдаётся уже
списком — за это отвечает валидатор:

```python
# backend/app/schemas/schemas.py
class JobResponse(BaseModel):
    id: int
    filename: str
    language: str | None = None
    files: list[str] = []
    status: JobStatus
    created_at: datetime | None = None
    # ... started_at, finished_at, stdout, stderr, exit_code

    @field_validator('files', mode='before')
    @classmethod
    def _parse_files(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (ValueError, TypeError):
                return []
        return v or []
```

---

## 8. Frontend подробно

### 8.1 Структура компонентов

```
App
├── Header               — шапка
├── JobRunner            — форма загрузки (dropzone + кнопки)
├── JobResult            — показ результата (сам грузит job по id, опрашивает статус)
└── History              — список прошлых запусков
```

`App` держит общее состояние — какой job сейчас показывается (`viewJobId`) — и передаёт колбэки вниз:

```tsx
// frontend/src/App.tsx
export default function App() {
  const [viewJobId, setViewJobId] = useState<number | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  function handleCreated(jobId: number) {
    setViewJobId(jobId)              // показать результат нового запуска
    setRefreshKey((k) => k + 1)      // обновить список истории
  }
  // ... <JobRunner onCreated={handleCreated} />
  //     {viewJobId && <JobResult jobId={viewJobId} />}
  //     <History selectedId={viewJobId} onSelect={setViewJobId} refreshKey={refreshKey} />
}
```

### 8.2 Загрузка: dropzone и трюк со скрытым input

Диалог выбора файлов может открыть только сам браузер по клику на `<input type="file">`. Поэтому
input прячут, а видимой делают стилизованную `<label>` — клик по ней браузер перенаправляет на input:

```tsx
// frontend/src/components/JobRunner.tsx
<label className="picker">
  Файлы
  <input type="file" multiple hidden onChange={(e) => setPicked(fromInput(e.target.files))} />
</label>
<label className="picker">
  Папка
  <input type="file" hidden
    // @ts-expect-error webkitdirectory
    webkitdirectory="" directory=""
    onChange={(e) => setPicked(fromInput(e.target.files))} />
</label>
```

Атрибут `webkitdirectory` переключает нативный диалог в режим выбора **папки целиком**. А пунктирная
рамка — это обычный CSS:

```css
.dropzone {
  border: 2px dashed var(--border-strong);  /* пунктир */
  border-radius: 14px;
}
.dropzone.over {                             /* подсветка при перетаскивании */
  border-color: var(--green);
  background: var(--green-soft-bg);
}
```

### 8.3 Сбор файлов и относительные пути

Файлы могут прийти двумя путями: из `<input>` (кнопки) или из drag-and-drop. Это разные API, поэтому
в `collectFiles.ts` две функции. Для input всё просто — берём `webkitRelativePath` (заполнен при
выборе папки) или имя файла:

```typescript
// frontend/src/collectFiles.ts
export function fromInput(list: FileList | null): PickedFile[] {
  if (!list) return []
  return Array.from(list).map((f) => ({
    file: f,
    path: (f as File & { webkitRelativePath?: string }).webkitRelativePath || f.name,
  }))
}
```

Для перетаскивания папки нужно **рекурсивно обойти дерево** через `webkitGetAsEntry`:

```typescript
async function walk(entry: FileSystemEntry, prefix: string, out: PickedFile[]): Promise<void> {
  if (entry.isFile) {
    const fileEntry = entry as FileSystemFileEntry
    const file = await new Promise<File>((resolve, reject) => fileEntry.file(resolve, reject))
    out.push({ file, path: prefix + entry.name })
    return
  }
  if (entry.isDirectory) {
    const reader = (entry as FileSystemDirectoryEntry).createReader()
    const readBatch = () =>
      new Promise<FileSystemEntry[]>((resolve, reject) => reader.readEntries(resolve, reject))
    let batch = await readBatch()
    while (batch.length) {                          // readEntries отдаёт файлы порциями
      for (const child of batch) await walk(child, prefix + entry.name + '/', out)
      batch = await readBatch()
    }
  }
}
```

Относительный путь потом отправляется на сервер как имя файла в multipart:

```typescript
// frontend/src/api.ts
export async function uploadScript(files: PickedFile[]): Promise<Job> {
  const form = new FormData()
  for (const { file, path } of files) form.append('files', file, path)  // 3-й аргумент = путь
  const res = await fetch(`${API_BASE}/jobs/`, { method: 'POST', body: form })
  // ...
}
```

При выборе папки браузер добавляет её имя ко всем путям (`myproject/main.py`), поэтому общий
корневой каталог срезается функцией `stripCommonRoot`, чтобы `main.py` оказался в корне проекта.

### 8.4 Определение языка на клиенте

Логика `detect` из backend **продублирована** на клиенте (`languages.ts`) — чтобы сразу подсветить
язык и точку входа ещё до отправки, и включить/выключить кнопку «Запустить». Это осознанная
избыточность ради отзывчивости интерфейса; финальное решение всё равно принимает сервер.

### 8.5 Поллинг статуса и история

`JobResult` сам загружает работу по id и **опрашивает** её раз в секунду, пока она не завершится:

```tsx
// frontend/src/components/JobResult.tsx
useEffect(() => {
  if (!job || job.status === 'FINISHED' || job.status === 'FAILED') return
  pollRef.current = window.setInterval(async () => {
    setJob(await getJob(jobId))
  }, 1000)
  return () => { if (pollRef.current) window.clearInterval(pollRef.current) }
}, [job?.status, jobId])
```

`History` опрашивает список всех работ раз в 2 секунды, поэтому статусы в истории обновляются
автоматически, а новые запуски появляются сами.

---

## 9. Безопасность и изоляция

Платформа исполняет **произвольный чужой код**, поэтому изоляция — критична. Полный список мер:

| Флаг / мера | От чего защищает |
|-------------|------------------|
| `--network none` (запуск) | Утечка данных, атаки на внутреннюю сеть, майнинг |
| `--read-only` | Модификация файловой системы, закрепление |
| `--cap-drop ALL` | Использование Linux capabilities (raw sockets, mount и т.п.) |
| `--security-opt no-new-privileges` | Повышение привилегий через setuid-бинарники |
| `--user 65534:65534` | Работа от root внутри контейнера |
| `--memory` + `--memory-swap` | Исчерпание памяти хоста |
| `--cpus` | Захват всего CPU |
| `--pids-limit` | Fork-бомбы |
| `--tmpfs /tmp:size=16m` | Заполнение диска через /tmp |
| Таймаут + `docker kill` | Бесконечные циклы, зависания |
| Обрезка вывода | Переполнение памяти/диска гигабайтами вывода |
| `_safe_relpath` | Path traversal (`../../etc/passwd`) при загрузке |
| `shlex.quote` | Инъекции в shell-команды сборки |
| Лимит размера файлов | Загрузка гигантских файлов |

**Осознанные компромиссы:**

- Фаза **сборки** менее ограничена: файловая система на запись, а для `pip`/`cargo`/`go mod` включена
  сеть. Это неизбежно — установка зависимостей требует сети. Лимиты памяти/CPU/времени при этом
  сохраняются.
- В docker-compose воркер монтирует `/var/run/docker.sock`, что фактически даёт ему root-права на
  хосте (Docker-out-of-Docker). Для учебного проекта это приемлемо, но в продакшене так не делают —
  там применяют отдельный раннер, rootless Docker или песочницы вроде gVisor.

---

## 10. Поддержка языков

| Язык | Признак | Образ | Сборка | Запуск |
|------|---------|-------|--------|--------|
| Python | `.py` / `main.py` | `python:3.12-slim` | `pip install` (если есть `requirements.txt`) | `python <файл>` |
| C | `.c` | `gcc:13` | `gcc -O2 -std=c17 *.c -o app` | `./app` |
| C++ | `.cpp` / `.cc` / `.cxx` | `gcc:13` | `g++ -O2 -std=c++17 *.cpp -o app` | `./app` |
| Rust (один файл) | `.rs` | `rust:1-slim` | `rustc -O main.rs -o app` | `./app` |
| Rust (Cargo) | `Cargo.toml` | `rust:1-slim` | `cargo build --release` | найденный бинарник |
| Go | `.go` | `golang:1` | `go build -o app .` | `./app` |
| Go (модули) | `go.mod` | `golang:1` | `go build -o app .` (с сетью) | `./app` |

Точка входа для компилируемых языков не важна на уровне отдельного файла — компилируются **все**
исходники, а `main` находит компоновщик. Для Python и одиночного Rust точка входа — это `main.py` /
`main.rs` (или единственный файл соответствующего расширения).

---

## 11. Запуск проекта

### Вариант A. Весь стек через docker-compose (рекомендуется)

```bash
cp .env.example .env          # переменные БД (уже заполнены)
docker compose up --build
```

Поднимутся пять сервисов: `db` (Postgres), `redis`, `backend` (:8000), `worker`, `frontend` (:8080).
Открой **http://localhost:8080**.

При первом запуске каждого языка скачается образ тулчейна (`gcc:13`, `rust:1-slim`, `golang:1`,
`python:3.12-slim`) — это разово и вне таймаута выполнения.

> **Важно про Docker-out-of-Docker:** воркер запускает контейнеры через хостовый демон
> (`/var/run/docker.sock`), а папка `storage` смонтирована по одинаковому пути `/var/emul/storage`
> и в контейнере, и на хосте — иначе `-v` в дочерних контейнерах не разрешился бы правильно.

### Вариант B. Локальная разработка

Понадобятся запущенные PostgreSQL и (опционально) Redis, а также доступ к Docker.

```bash
# 1. Backend
cd backend
python -m venv .venv && ./.venv/bin/pip install -r requirements.txt
# создать backend/.env с DB_HOST/DB_PORT/DB_USER/DB_PASS/DB_NAME
./.venv/bin/uvicorn app.main:app --reload          # API на :8000

# 2. Воркер (в отдельном терминале; без него задачи копятся в очереди)
./.venv/bin/arq app.worker.WorkerSettings

# 3. Frontend
cd frontend
npm install
npm run dev                                        # Vite на :5173
```

Без Redis приложение всё равно работает — задачи выполняются прямо в процессе API через
`BackgroundTasks` (фолбэк).

Пользователю Linux нужен доступ к Docker без sudo:

```bash
sudo usermod -aG docker $USER && newgrp docker
```

---

## 12. Справочник конфигурации

Все параметры задаются через переменные окружения или `.env` (см. `Settings` в `config.py`).

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `DB_HOST/PORT/USER/PASS/NAME` | — | Подключение к PostgreSQL |
| `REDIS_URL` | `redis://localhost:6379` | Подключение к Redis (очередь) |
| `MAX_CONCURRENT_JOBS` | `4` | Сколько задач воркер выполняет параллельно |
| `DOCKER_IMAGE` | `python:3.12-slim` | Образ для Python |
| `IMAGE_GCC` | `gcc:13` | Образ для C/C++ |
| `IMAGE_RUST` | `rust:1-slim` | Образ для Rust |
| `IMAGE_GO` | `golang:1` | Образ для Go |
| `RUN_TIMEOUT_SEC` | `10` | Лимит времени выполнения |
| `BUILD_TIMEOUT_SEC` | `180` | Лимит времени сборки/установки |
| `MEM_LIMIT` | `128m` | Лимит памяти при запуске |
| `BUILD_MEM_LIMIT` | `1g` | Лимит памяти при сборке |
| `CPU_LIMIT` | `0.5` | Доля CPU |
| `PIDS_LIMIT` | `64` | Максимум процессов в контейнере |
| `OUTPUT_LIMIT_BYTES` | `65536` | Максимальный размер stdout/stderr |
| `MAX_SCRIPT_BYTES` | `1048576` | Максимальный суммарный размер файлов |
| `STORAGE_DIR` | `storage/jobs` | Где хранятся загруженные проекты |
| `IMAGE_PULL_RETRIES` | `3` | Число попыток скачать образ |

---

## 13. Тестовые проекты

В папке `test/` лежат готовые проекты для проверки каждой возможности — перетащи папку в браузер:

| Папка | Что проверяет |
|-------|---------------|
| `1_single/` | Python, один файл |
| `2_multifile/` | Python, несколько файлов с импортами |
| `3_subfolder/` | Python, подпапка-пакет |
| `4_with_deps/` | Python + `requirements.txt` (`cowsay`) |
| `5_error/` | Обработка ошибки (traceback, exit code ≠ 0) |
| `6_timeout/` | Превышение лимита времени |
| `7_c/` | C (несколько файлов + заголовок) |
| `8_cpp/` | C++ |
| `9_rust/` | Rust |
| `10_go/` | Go |

Подробности — в `test/README.md`.

---

## 14. Устранение неполадок

**`permission denied ... /var/run/docker.sock`** — пользователь не в группе `docker`:
```bash
sudo usermod -aG docker $USER && newgrp docker
```

**`TLS handshake timeout` / `auth.docker.io ... EOF` при скачивании образа** — недоступен Docker Hub.
Решения: скачать образы заранее (`docker pull rust:1-slim` и т.д.), настроить registry-зеркало в
`/etc/docker/daemon.json`, или перенести образы через `docker save`/`docker load`.

**Работа «зависла» в статусе `QUEUED`** — не запущен воркус (`arq app.worker.WorkerSettings`) или
недоступен Redis. Проверь, что воркер работает и `REDIS_URL` корректен.

**Программа сразу падает по таймауту** — при первом запуске образ ещё качается. Скачивание вынесено
за таймаут, но если образа нет и сеть плохая — сначала выполни `docker pull` вручную.

---

## 15. Ограничения и планы развития

**Текущие ограничения:**
- Нет аутентификации — все работы общие и анонимные.
- Нет очистки старых проектов в `storage/` (копятся бесконечно).
- Компиляция не кэшируется — одинаковые проекты собираются каждый раз заново.
- GUI-приложения (tkinter/PyQt) не поддерживаются — нет графического дисплея.

**Возможные улучшения:**
- Аутентификация и история по пользователю, квоты, rate limiting.
- Живой стриминг логов через WebSocket/SSE вместо поллинга.
- Онлайн-редактор кода (Monaco/CodeMirror) прямо в браузере.
- Кэш образов и зависимостей (`.deps`, cargo/go module cache) между запусками.
- Alembic для миграций вместо самодельной авто-миграции.
- Усиление изоляции: seccomp-профили, gVisor, rootless Docker.
- Метрики выполнения (время, пиковая память) и очистка storage по расписанию.

---

*Проект создан в учебных целях для демонстрации связки React + FastAPI + Docker
и принципов безопасного исполнения недоверенного кода.*
