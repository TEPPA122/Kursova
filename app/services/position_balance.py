from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Account, Position

PROFIT_STATUSES = {"WIN", "PROFIT"}
LOSS_STATUSES = {"LOSS", "STOP"}


def position_balance_contribution(status: str, pnl_amount: float) -> float:
    """Return the signed amount a position contributes to its account balance."""
    normalized_status = status.strip().upper()
    amount = abs(pnl_amount)
    if normalized_status in PROFIT_STATUSES:
        return amount
    if normalized_status in LOSS_STATUSES:
        return -amount
    return 0.0


async def recalculate_account_balance(
    db: AsyncSession, account_id: int | None
) -> None:
    if account_id is None:
        return

    account = await db.scalar(
        select(Account)
        .where(Account.id == account_id)
        .with_for_update()
    )
    if account is None:
        raise ValueError(f"Account {account_id} was not found")

    positions_result = await db.execute(
        select(Position).where(Position.account_id == account_id)
    )
    closed_pnl = sum(
        position_balance_contribution(position.status, position.pnl_amount)
        for position in positions_result.scalars()
    )
    account.current_balance = account.initial_balance + closed_pnl


async def recalculate_all_account_balances(db: AsyncSession) -> None:
    accounts_result = await db.execute(select(Account))
    for account in accounts_result.scalars():
        await recalculate_account_balance(db, account.id)
