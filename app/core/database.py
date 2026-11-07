from collections.abc import AsyncGenerator

import ssl as ssl_lib
from sqlalchemy.ext.asyncio import create_async_engine
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Settings(BaseSettings):
    database_url: str = (
        "postgresql://postgres:postgres@localhost:5432/kursova_oop"
    )

    fred_api_key: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

database_url = settings.database_url
if database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://", "postgresql+asyncpg://", 1
    )

ssl_context = ssl_lib.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl_lib.CERT_NONE

engine = create_async_engine(
    database_url,
    connect_args={"ssl": ssl_context},
    echo=True,
)
SessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as db:
        yield db


async def init_db() -> None:
    from app.models import models

    _ = models
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with SessionLocal() as db:
        from app.models.models import Position, TradingPair
        from app.services.position_balance import recalculate_all_account_balances
        from sqlalchemy import select

        existing_pairs = await db.execute(select(TradingPair.symbol))
        known_symbols = set(existing_pairs.scalars().all())
        positions = await db.execute(select(Position))
        for position in positions.scalars().all():
            normalized_symbol = position.pair.strip().upper()
            if normalized_symbol and normalized_symbol not in known_symbols:
                db.add(TradingPair(symbol=normalized_symbol))
                known_symbols.add(normalized_symbol)
            if position.pair != normalized_symbol:
                position.pair = normalized_symbol
        await recalculate_all_account_balances(db)
        await db.commit()
