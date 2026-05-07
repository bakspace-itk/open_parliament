from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import copilot, laws, navigator, proposals
from app.config import settings

app = FastAPI(title="Open Parliament", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(laws.router)
app.include_router(proposals.router)
app.include_router(copilot.router)
app.include_router(navigator.router)


@app.get("/health")
def health():
    return {"status": "ok", "principles_version": settings.principles_version}
