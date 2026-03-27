import logging, os

from livekit.api import LiveKitAPI
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import user, auth, dashboard


app = FastAPI(
    title="Cypher",
    description="A System controling tool",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(user.router)
app.include_router(dashboard.router)

app.mount("/api/v1/user/dashboard", dashboard.socket_app)

@app.get("/", tags=["root"])
async def root():
    return {"message": "Hello!! Wellcome to Cypher"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, port=8000, host="0.0.0.0")

    