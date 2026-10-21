from collections import defaultdict
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Account, Position
from app.schemas.dashboard import (
    DashboardAnalytics,
    EquityPoint,
    PairPerformance,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent.parent / "templates"
)

CLOSED_STATUSES = {"WIN", "LOSS", "BREAKEVEN"}


def calculate_dashboard_analytics(
    accounts: list[Account], positions: list[Position]
) -> DashboardAnalytics:
    closed_positions = [
        position
        for position in positions
        if position.status.upper() in CLOSED_STATUSES
    ]
    total_pnl = sum(position.pnl_amount for position in positions)
    net_profit = sum(position.pnl_amount for position in closed_positions)
    winning_trades = [
        position for position in closed_positions if position.pnl_amount > 0
    ]
    gross_profit = sum(position.pnl_amount for position in winning_trades)
    gross_loss = abs(
        sum(
            position.pnl_amount
            for position in closed_positions
            if position.pnl_amount < 0
        )
    )
    profit_factor = gross_profit / gross_loss if gross_loss else None
    win_rate_pct = (
        len(winning_trades) / len(closed_positions) * 100
        if closed_positions
        else 0.0
    )

    equity = sum(account.initial_balance for account in accounts)
    sorted_closed_positions = sorted(
        closed_positions, key=lambda item: item.created_at
    )
    equity_curve = []
    if sorted_closed_positions:
        equity_curve.append(
            EquityPoint(
                date=sorted_closed_positions[0].created_at,
                balance=equity,
            )
        )
    for position in sorted_closed_positions:
        equity += position.pnl_amount
        equity_curve.append(
            EquityPoint(date=position.created_at, balance=equity)
        )

    pair_totals: defaultdict[str, float] = defaultdict(float)
    for position in closed_positions:
        pair_totals[position.pair] += position.pnl_amount
    pairs_performance = [
        PairPerformance(pair=pair, pnl=pnl)
        for pair, pnl in sorted(
            pair_totals.items(), key=lambda item: item[1], reverse=True
        )
    ]

    return DashboardAnalytics(
        total_account_balance=sum(account.current_balance for account in accounts),
        total_trades=len(positions),
        win_rate_pct=win_rate_pct,
        profit_factor=profit_factor,
        total_pnl=total_pnl,
        net_profit=net_profit,
        equity_curve=equity_curve,
        pairs_performance=pairs_performance,
    )


async def load_dashboard_analytics(db: AsyncSession) -> DashboardAnalytics:
    accounts_result = await db.execute(select(Account))
    positions_result = await db.execute(select(Position))
    return calculate_dashboard_analytics(
        list(accounts_result.scalars().all()),
        list(positions_result.scalars().all()),
    )


@router.get("/analytics", response_model=DashboardAnalytics)
async def dashboard_analytics(
    db: AsyncSession = Depends(get_db),
) -> DashboardAnalytics:
    return await load_dashboard_analytics(db)


@router.get("/page")
async def dashboard_page(
    request: Request, db: AsyncSession = Depends(get_db)
):
    analytics = await load_dashboard_analytics(db)
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"analytics": analytics.model_dump(mode="json")},
    )
