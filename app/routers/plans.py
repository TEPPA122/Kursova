from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.models import PlanUpdate, WeeklyPlan
from app.schemas.plan import (
    PlanUpdateCreate,
    PlanUpdateResponse,
    WeeklyPlanCreate,
    WeeklyPlanResponse,
    WeeklyPlanUpdate,
)

router = APIRouter(prefix="/plans", tags=["Plans"])
templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent.parent / "templates"
)


@router.post("/", response_model=WeeklyPlanResponse, status_code=status.HTTP_201_CREATED)
async def create_plan(
    plan: WeeklyPlanCreate, db: AsyncSession = Depends(get_db)
) -> WeeklyPlan:
    plan_data = plan.model_dump()
    if plan_data.get("start_date") and plan_data["start_date"].tzinfo is not None:
        plan_data["start_date"] = plan_data["start_date"].replace(tzinfo=None)

    db_plan = WeeklyPlan(**plan_data)
    db.add(db_plan)
    await db.commit()
    await db.refresh(db_plan)
    await db.refresh(db_plan, ["updates"])
    return db_plan


@router.get("/", response_model=list[WeeklyPlanResponse])
async def get_plans(db: AsyncSession = Depends(get_db)) -> list[WeeklyPlan]:
    result = await db.execute(
        select(WeeklyPlan).options(selectinload(WeeklyPlan.updates))
    )
    return list(result.scalars().all())


@router.get("/view/{plan_id}")
async def view_plan(
    plan_id: int, request: Request, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(WeeklyPlan)
        .options(selectinload(WeeklyPlan.updates))
        .where(WeeklyPlan.id == plan_id)
    )
    plan = result.scalar_one_or_none()
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Weekly plan not found",
        )
    return templates.TemplateResponse(
        request=request,
        name="plan.html",
        context={"plan": plan, "plans": await _load_plans(db)},
    )


@router.get("/page")
async def plans_page(request: Request, db: AsyncSession = Depends(get_db)):
    return templates.TemplateResponse(
        request=request,
        name="plan.html",
        context={"plan": None, "plans": await _load_plans(db)},
    )


async def _load_plans(db: AsyncSession) -> list[WeeklyPlan]:
    result = await db.execute(
        select(WeeklyPlan)
        .options(selectinload(WeeklyPlan.updates))
        .order_by(WeeklyPlan.start_date.desc())
    )
    return list(result.scalars().all())


@router.get("/{plan_id}", response_model=WeeklyPlanResponse)
async def get_plan(
    plan_id: int, db: AsyncSession = Depends(get_db)
) -> WeeklyPlan:
    result = await db.execute(
        select(WeeklyPlan)
        .options(selectinload(WeeklyPlan.updates))
        .where(WeeklyPlan.id == plan_id)
    )
    plan = result.scalar_one_or_none()
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Weekly plan not found",
        )
    return plan


@router.patch("/{plan_id}", response_model=WeeklyPlanResponse)
async def update_plan(
    plan_id: int,
    update: WeeklyPlanUpdate,
    db: AsyncSession = Depends(get_db),
) -> WeeklyPlan:
    plan = await db.get(WeeklyPlan, plan_id)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Weekly plan not found",
        )

    update_data = update.model_dump(exclude_unset=True)
    if update_data.get("start_date") and update_data["start_date"].tzinfo is not None:
        update_data["start_date"] = update_data["start_date"].replace(tzinfo=None)
    for field, value in update_data.items():
        setattr(plan, field, value)
    await db.commit()
    await db.refresh(plan)
    await db.refresh(plan, ["updates"])
    return plan


@router.post(
    "/{plan_id}/updates",
    response_model=PlanUpdateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_plan_update(
    plan_id: int,
    update: PlanUpdateCreate,
    db: AsyncSession = Depends(get_db),
) -> PlanUpdate:
    plan = await db.get(WeeklyPlan, plan_id)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Weekly plan not found",
        )

    new_update = PlanUpdate(plan_id=plan_id, **update.model_dump())
    db.add(new_update)
    await db.commit()
    await db.refresh(new_update)
    return new_update
