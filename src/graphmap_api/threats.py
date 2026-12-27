from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Annotated
from uuid import UUID

import msgspec
from advanced_alchemy.extensions.litestar import repository, service
from litestar import Controller, delete, get, post
from litestar.di import Provide
from sqlalchemy.ext.asyncio import AsyncSession

from graphmap_api.models import Threat

Lat = Annotated[float, msgspec.Meta(ge=-90, le=90)]
Lon = Annotated[float, msgspec.Meta(ge=-180, le=180)]
Polygon = Annotated[list[tuple[Lat, Lon]], msgspec.Meta(min_length=3)]


class ThreatCreate(msgspec.Struct):
    polygon: Polygon
    name: str | None = None


class ThreatRead(msgspec.Struct):
    id: UUID
    name: str | None
    polygon: list[tuple[float, float]]
    created_at: datetime


class ThreatService(service.SQLAlchemyAsyncRepositoryService[Threat]):
    class Repo(repository.SQLAlchemyAsyncRepository[Threat]):
        model_type = Threat

    repository_type = Repo


async def provide_threat_service(db_session: AsyncSession) -> AsyncGenerator[ThreatService]:
    async with ThreatService.new(session=db_session) as svc:
        yield svc


class ThreatController(Controller):
    path = "/threats"
    tags = ["threats"]
    dependencies = {"threat_service": Provide(provide_threat_service)}

    @get()
    async def list_threats(self, threat_service: ThreatService) -> list[ThreatRead]:
        threats = await threat_service.list()
        return [threat_service.to_schema(t, schema_type=ThreatRead) for t in threats]

    @post()
    async def create_threat(self, threat_service: ThreatService, data: ThreatCreate) -> ThreatRead:
        threat = await threat_service.create(msgspec.structs.asdict(data))
        return threat_service.to_schema(threat, schema_type=ThreatRead)

    @delete("/{threat_id:uuid}")
    async def delete_threat(self, threat_service: ThreatService, threat_id: UUID) -> None:
        await threat_service.delete(threat_id)
