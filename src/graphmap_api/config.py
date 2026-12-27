import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    core_url: str


def load_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL", "postgresql+asyncpg://graphmap:graphmap@localhost:5432/graphmap"
        ),
        core_url=os.getenv("CORE_URL", "http://localhost:3000"),
    )
