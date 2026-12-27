from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(prefix="/demo")

DEMO_PAGE = Path(__file__).parents[1] / "static" / "demo" / "index.html"

@router.get("")
def demo_page():
    return FileResponse(DEMO_PAGE, headers={"Cache-Control": "no-store"})
