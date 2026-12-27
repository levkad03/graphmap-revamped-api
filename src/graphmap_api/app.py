from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from advanced_alchemy.extensions.litestar import (
    AsyncSessionConfig,
    SQLAlchemyAsyncConfig,
    SQLAlchemyPlugin,
)
from litestar import Litestar
from litestar.config.cors import CORSConfig
from litestar.datastructures import State
from litestar.di import Provide

from graphmap_api.config import load_settings
from graphmap_api.errors import exception_handlers
from graphmap_api.health import health
from graphmap_api.route import route
from graphmap_api.threats import ThreatController

settings = load_settings()

db_config = SQLAlchemyAsyncConfig(
    connection_string=settings.database_url,
    session_config=AsyncSessionConfig(expire_on_commit=False),
    before_send_handler="autocommit",
    # Our handlers in errors.py map repository errors to { error, message }
    set_default_exception_handler=False,
)


@asynccontextmanager
async def core_client(app: Litestar) -> AsyncGenerator[None]:
    # One HTTP client for the whole app: keeps connections to the core open
    async with httpx.AsyncClient(base_url=settings.core_url) as client:
        app.state.core = client
        yield


def provide_core(state: State) -> httpx.AsyncClient:
    return state.core


app = Litestar(
    route_handlers=[health, ThreatController, route],
    plugins=[SQLAlchemyPlugin(config=db_config)],
    lifespan=[core_client],
    dependencies={"core": Provide(provide_core, sync_to_thread=False)},
    cors_config=CORSConfig(allow_origins=settings.cors_origins),
    exception_handlers=exception_handlers,
)
