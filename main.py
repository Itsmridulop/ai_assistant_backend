from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from routers import user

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

app.include_router(user.router)

@app.get("/", tags=["root"])
async def root():
    return {"message": "Hello!! Wellcome to Cypher"}




# @app.websocket("/ws")
# async def websocket_endpoint(websocket: WebSocket):
#     await websocket.accept()
#     try:
#         while True:
#             data = get_system_data()
#             await websocket.send_text(json.dumps(data))
#             await asyncio.sleep(10)
#     except Exception as e:
#         print(f"WebSocket error: {e}")
#     finally:
#         await websocket.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)