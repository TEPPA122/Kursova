from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

from app.core.database import init_db
from app.routers.plans import router as plans_router
from app.routers.positions import router as positions_router
from app.routers.dashboard import router as dashboard_router
from app.routers.macro import router as macro_router


BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")

app = FastAPI(title="Trading Journal")
app.include_router(plans_router)
app.include_router(positions_router)
app.include_router(dashboard_router)
app.include_router(macro_router)


@app.on_event("startup")
async def startup() -> None:
    await init_db()


@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Trading Journal Online"},
    )
