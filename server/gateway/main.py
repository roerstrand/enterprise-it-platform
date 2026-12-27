from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from gateway.api import (
    audit_events,
    authentication,
    changes,
    configuration_items,
    demo_page,
    incidents,
    users,
)
from gateway.middleware.security_headers import SecurityHeadersMiddleware

from prometheus_fastapi_instrumentator import Instrumentator

STATIC_FOLDER = Path(__file__).parent / "static"

app = FastAPI()

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_FOLDER), name="static")
for api_module in (
    demo_page,
    authentication,
    users,
    incidents,
    configuration_items,
    changes,
    audit_events,
):
    app.include_router(api_module.router)

Instrumentator().instrument(app).expose(app)

@app.get("/")
def root():
    return {"message": "Hello from my first microservice"}
