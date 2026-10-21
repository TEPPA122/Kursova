from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.models import Account, Position, WeeklyPlan
from app.schemas.position import (
    AccountCreate,
    AccountResponse,
    PositionCreate,
    PositionResponse,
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
    "/positions/",
    response_model=PositionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_position(
    position: PositionCreate, db: AsyncSession = Depends(get_db)
) -> Position:
    if position.account_id is not None and await db.get(Account, position.account_id) is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if position.plan_id is not None and await db.get(WeeklyPlan, position.plan_id) is None:
        raise HTTPException(status_code=404, detail="Weekly plan not found")
    if (
        position.parent_trade_id is not None
        and await db.get(Position, position.parent_trade_id) is None
    ):
        raise HTTPException(status_code=404, detail="Parent trade not found")

    db_position = Position(**position.model_dump())
    db.add(db_position)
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
    return templates.TemplateResponse(
        request=request,
        name="positions.html",
        context={
            "positions": list(positions_result.scalars().all()),
            "accounts": list(accounts_result.scalars().all()),
            "plans": list(plans_result.scalars().all()),
            "parent_trades": list(parent_trades_result.scalars().all()),
        },
    )
