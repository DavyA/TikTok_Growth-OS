from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import Base, engine
from .routers import auth, exports, videos, insights


Base.metadata.create_all(bind=engine)

app = FastAPI(title="TikTok Growth-OS", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(videos.router)
app.include_router(exports.router)
app.include_router(insights.router)


@app.get("/health")
def health():
    return {"status": "ok"}
