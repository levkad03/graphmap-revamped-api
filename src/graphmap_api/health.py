import httpx
from litestar import Response, get
from litestar.status_codes import HTTP_200_OK, HTTP_503_SERVICE_UNAVAILABLE
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession


@get("/health")
async def health(db_session: AsyncSession, core: httpx.AsyncClient) -> Response[dict[str, str]]:
    checks = {"db": "ok", "core": "ok"}

    try:
        await db_session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        checks["db"] = "down"

    try:
        r = await core.get("/health", timeout=2)
        r.raise_for_status()
    except httpx.HTTPError:
        checks["core"] = "down"

    ok = all(v == "ok" for v in checks.values())
    return Response(checks, status_code=HTTP_200_OK if ok else HTTP_503_SERVICE_UNAVAILABLE)
