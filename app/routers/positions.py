from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.models import Account, Position, TradingPair, WeeklyPlan
from app.services.position_balance import recalculate_account_balance
from app.schemas.position import (
    AccountCreate,
    AccountResponse,
    PositionCreate,
    PositionResponse,
    PositionUpdate,
    TradingPairCreate,
    TradingPairResponse,
)

router = APIRouter(tags=["Positions"])
templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent.parent / "templates"
)


@router.post(
    "/accounts/",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_account(
    account: AccountCreate, db: AsyncSession = Depends(get_db)
) -> Account:
    db_account = Account(
        name=account.name,
        initial_balance=account.initial_balance,
        current_balance=account.initial_balance,
    )
    db.add(db_account)
    await db.commit()
    await db.refresh(db_account)
    return db_account


@router.get("/accounts/", response_model=list[AccountResponse])
async def get_accounts(db: AsyncSession = Depends(get_db)) -> list[Account]:
    result = await db.execute(select(Account).order_by(Account.name))
    return list(result.scalars().all())


@router.post(
    "/pairs/",
    response_model=TradingPairResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_pair(
    pair: TradingPairCreate, db: AsyncSession = Depends(get_db)
) -> TradingPair:
    symbol = pair.symbol.strip().upper()
    if not symbol:
        raise HTTPException(status_code=400, detail="Trading pair is required")
    existing_pair = await db.scalar(
        select(TradingPair).where(TradingPair.symbol == symbol)
    )
    if existing_pair is not None:
        raise HTTPException(status_code=409, detail="Trading pair already exists")
    db_pair = TradingPair(symbol=symbol)
    db.add(db_pair)
    await db.commit()
    await db.refresh(db_pair)
    return db_pair


@router.get("/pairs/", response_model=list[TradingPairResponse])
async def get_pairs(db: AsyncSession = Depends(get_db)) -> list[TradingPair]:
    result = await db.execute(select(TradingPair).order_by(TradingPair.symbol))
    return list(result.scalars().all())


@router.post(
    "/positions/",
    response_model=PositionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_position(
    position: PositionCreate, db: AsyncSession = Depends(get_db)
) -> Position:
    pair = await db.scalar(
        select(TradingPair).where(TradingPair.symbol == position.pair.strip().upper())
    )
    if pair is None:
        raise HTTPException(status_code=400, detail="Select a valid trading pair")
    if position.account_id is not None and await db.get(Account, position.account_id) is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if position.plan_id is not None and await db.get(WeeklyPlan, position.plan_id) is None:
        raise HTTPException(status_code=404, detail="Weekly plan not found")
    if (
        position.parent_trade_id is not None
        and await db.get(Position, position.parent_trade_id) is None
    ):
        raise HTTPException(status_code=404, detail="Parent trade not found")

    position_data = position.model_dump()
    position_data["pair"] = pair.symbol
    db_position = Position(**position_data)
    db.add(db_position)
    await db.flush()
    await recalculate_account_balance(db, db_position.account_id)
    await db.commit()
    await db.refresh(db_position)
    return db_position


@router.get("/positions/page")
async def positions_page(
    request: Request, db: AsyncSession = Depends(get_db)
):
    positions_result = await db.execute(
        select(Position)
        .options(
            selectinload(Position.account),
            selectinload(Position.plan),
            selectinload(Position.parent_trade),
        )
        .order_by(Position.created_at.desc())
    )
    accounts_result = await db.execute(select(Account).order_by(Account.name))
    plans_result = await db.execute(
        select(WeeklyPlan).order_by(WeeklyPlan.start_date.desc())
    )
    parent_trades_result = await db.execute(
        select(Position)
        .where(Position.parent_trade_id.is_(None))
        .order_by(Position.created_at.desc())
    )
    pairs_result = await db.execute(select(TradingPair).order_by(TradingPair.symbol))
    return templates.TemplateResponse(
        request=request,
        name="positions.html",
        context={
            "positions": list(positions_result.scalars().all()),
            "accounts": list(accounts_result.scalars().all()),
            "plans": list(plans_result.scalars().all()),
            "parent_trades": list(parent_trades_result.scalars().all()),
            "pairs": list(pairs_result.scalars().all()),
        },
    )


@router.get("/positions/{position_id}", response_model=PositionResponse)
async def get_position(
    position_id: int, db: AsyncSession = Depends(get_db)
) -> Position:
    position = await db.get(Position, position_id)
    if position is None:
        raise HTTPException(status_code=404, detail="Position not found")
    return position


@router.patch("/positions/{position_id}", response_model=PositionResponse)
async def update_position(
    position_id: int,
    update: PositionUpdate,
    db: AsyncSession = Depends(get_db),
) -> Position:
    position = await db.get(Position, position_id)
    if position is None:
        raise HTTPException(status_code=404, detail="Position not found")

    old_account_id = position.account_id
    update_data = update.model_dump()
    pair = await db.scalar(
        select(TradingPair).where(TradingPair.symbol == update_data["pair"].strip().upper())
    )
    if pair is None:
        raise HTTPException(status_code=400, detail="Select a valid trading pair")
    if update_data["parent_trade_id"] == position_id:
        raise HTTPException(status_code=400, detail="A position cannot be its own parent")
    if update_data["account_id"] is not None and await db.get(Account, update_data["account_id"]) is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if update_data["plan_id"] is not None and await db.get(WeeklyPlan, update_data["plan_id"]) is None:
        raise HTTPException(status_code=404, detail="Weekly plan not found")
    if update_data["parent_trade_id"] is not None and await db.get(Position, update_data["parent_trade_id"]) is None:
        raise HTTPException(status_code=404, detail="Parent trade not found")

    update_data["pair"] = pair.symbol
    for field, value in update_data.items():
        setattr(position, field, value)
    await db.flush()
    account_ids = {old_account_id, position.account_id}
    for account_id in sorted(account_id for account_id in account_ids if account_id is not None):
        await recalculate_account_balance(db, account_id)
    await db.commit()
    await db.refresh(position)
    return position


@router.delete("/positions/{position_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_position(
    position_id: int, db: AsyncSession = Depends(get_db)
) -> None:
    position = await db.get(Position, position_id)
    if position is None:
        raise HTTPException(status_code=404, detail="Position not found")

    account_id = position.account_id
    await db.delete(position)
    await db.flush()
    await recalculate_account_balance(db, account_id)
    await db.commit()
