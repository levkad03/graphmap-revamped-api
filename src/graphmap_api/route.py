from typing import Annotated, Literal

import httpx
import msgspec
from litestar import Response, post
from litestar.di import Provide
from litestar.status_codes import HTTP_503_SERVICE_UNAVAILABLE

from graphmap_api.threats import Lat, Lon, Polygon, ThreatService, provide_threat_service


class RouteRequest(msgspec.Struct):
    points: Annotated[list[tuple[Lat, Lon]], msgspec.Meta(min_length=2)]
    # Extra zones drawn by the user for this request only, on top of the stored ones
    threats: list[Polygon] = msgspec.field(default_factory=list)
    algorithm: Literal["alt", "dijkstra"] = "alt"


@post("/route", status_code=200, dependencies={"threat_service": Provide(provide_threat_service)})
async def route(
    data: RouteRequest,
    threat_service: ThreatService,
    core: httpx.AsyncClient,
) -> Response[bytes]:
    stored = [t.polygon for t in await threat_service.list()]
    body = {
        "points": data.points,
        "threats": stored + data.threats,
        "algorithm": data.algorithm,
    }

    try:
        r = await core.post("/route", json=body, timeout=10)
    except httpx.HTTPError:
        return Response(
            msgspec.json.encode(
                {"error": "core_unavailable", "message": "Routing service is not reachable"}
            ),
            status_code=HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json",
        )

    # Pass the core's answer through as is: route or { error, message }
    return Response(r.content, status_code=r.status_code, media_type="application/json")
