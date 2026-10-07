from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

from app.core.database import init_db


BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")

app = FastAPI(title="Trading Journal")


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Trading Journal Online"},
    )
