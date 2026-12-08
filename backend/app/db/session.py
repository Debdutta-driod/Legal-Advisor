"""Regional PostgreSQL session management with Row-Level Security (RLS) context binding."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import ResidencyRegion, Settings
from app.core.residency import resolve_residency
from app.core.security import AuthenticatedPrincipal


class RegionalDatabaseRouter:
    """Routes database sessions strictly to the regional Cloud SQL instance matching client residency."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engines: dict[ResidencyRegion, AsyncEngine] = {}
        self._makers: dict[ResidencyRegion, async_sessionmaker[AsyncSession]] = {}

    def _get_maker(self, region: ResidencyRegion) -> async_sessionmaker[AsyncSession]:
        if region not in self._makers:
            res = resolve_residency(region, self._settings)
            engine = create_async_engine(res.db_url, pool_pre_ping=True)
            self._engines[region] = engine
            self._makers[region] = async_sessionmaker(engine, expire_on_commit=False)
        return self._makers[region]

    @asynccontextmanager
    async def advisor_read_only_session(
        self,
        principal: AuthenticatedPrincipal,
    ) -> AsyncIterator[AsyncSession]:
        """
        Opens a READ-ONLY transaction bound to the advisor's PostgreSQL RLS session variables.
        In PostgreSQL, switches role to `app_advisor_ro` and enforces `SET TRANSACTION READ ONLY`.
        """
        maker = self._get_maker(principal.residency)
        async with maker() as session:
            async with session.begin():
                dialect = session.bind.dialect.name if session.bind else ""
                if dialect == "postgresql":
                    await session.execute(text("SET LOCAL ROLE app_advisor_ro"))
                    await session.execute(text("SET TRANSACTION READ ONLY"))
                    await session.execute(
                        text("SELECT set_config('app.current_user_id', :uid, true)"),
                        {"uid": str(principal.user_id)},
                    )
                    await session.execute(
                        text("SELECT set_config('app.current_role', :role, true)"),
                        {"role": principal.role},
                    )
                    await session.execute(
                        text("SELECT set_config('app.residency_region', :reg, true)"),
                        {"reg": principal.residency.value},
                    )
                yield session
