from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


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
    IMAGE_PULL_RETRIES: int = 3
    IMAGE_PULL_BACKOFF_SEC: int = 3

    RUN_TIMEOUT_SEC: int = 10
    BUILD_TIMEOUT_SEC: int = 180
    MEM_LIMIT: str = "128m"
    BUILD_MEM_LIMIT: str = "1g"
    CPU_LIMIT: str = "0.5"
    PIDS_LIMIT: int = 64
    OUTPUT_LIMIT_BYTES: int = 64 * 1024
    MAX_SCRIPT_BYTES: int = 1024 * 1024
    STORAGE_DIR: str = "storage/jobs"

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def DATABASE_URL_asyncpg(self):
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def DATABASE_URL_psycopg(self):
        return f"postgresql+psycopg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
