from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    initial_balance: Mapped[float] = mapped_column(Float, nullable=False)
    current_balance: Mapped[float] = mapped_column(Float, nullable=False)

    positions: Mapped[list["Position"]] = relationship(
        back_populates="account"
    )


class TradingPair(Base):
    __tablename__ = "trading_pairs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )


class WeeklyPlan(Base):
    __tablename__ = "weekly_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    zone_a: Mapped[str] = mapped_column(Text, nullable=False)
    target_b: Mapped[str] = mapped_column(Text, nullable=False)
    risk_pct: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    plan_b_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    invalidation_point: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    conclusion_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    conclusion_images: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    updates: Mapped[list["PlanUpdate"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    positions: Mapped[list["Position"]] = relationship(back_populates="plan")


class PlanUpdate(Base):
    __tablename__ = "plan_updates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("weekly_plans.id"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(
        String(2048), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    plan: Mapped["WeeklyPlan"] = relationship(back_populates="updates")


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("weekly_plans.id"), nullable=True
    )
    account_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("accounts.id"), nullable=True
    )
    parent_trade_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("positions.id"), nullable=True
    )
    pair: Mapped[str] = mapped_column(String(20), nullable=False)
    rr: Mapped[float] = mapped_column(Float, nullable=False)
    risk_pct: Mapped[float] = mapped_column(Float, nullable=False)
    pnl_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chart_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    plan: Mapped[Optional["WeeklyPlan"]] = relationship(
        back_populates="positions"
    )
    account: Mapped[Optional["Account"]] = relationship(
        back_populates="positions"
    )
    parent_trade: Mapped[Optional["Position"]] = relationship(
        remote_side=[id], back_populates="sub_trades"
    )
    sub_trades: Mapped[list["Position"]] = relationship(
        back_populates="parent_trade"
    )
