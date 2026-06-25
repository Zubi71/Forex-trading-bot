from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import json

from models import BrokerLoginData, BotStateResponse
from bot_manager import bot_manager

app = FastAPI(title="AI Forex Scalper API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class BasicResponse(BaseModel):
    message: str

@app.post("/api/broker/connect", response_model=BasicResponse)
async def connect_broker(data: BrokerLoginData):
    success, message = await bot_manager.connect(data)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {"message": "Successfully connected"}

@app.post("/api/broker/disconnect", response_model=BasicResponse)
async def disconnect_broker():
    bot_manager.disconnect()
    return {"message": "Disconnected"}

class StartBotRequest(BaseModel):
    mode: str = "safe"

@app.post("/api/bot/start", response_model=BasicResponse)
async def start_bot(request: StartBotRequest = StartBotRequest()):
    try:
        bot_manager.start_bot(performance_mode=request.mode)
        return {"message": f"Bot started in {request.mode} mode"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/bot/stop", response_model=BasicResponse)
async def stop_bot():
    bot_manager.stop_bot()
    return {"message": "Bot stopped"}

@app.get("/api/bot/state", response_model=BotStateResponse)
async def get_state():
    return bot_manager.get_state()

# Websocket for real-time frontend updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            state = bot_manager.get_state()
            # Serialize
            await websocket.send_text(state.model_dump_json())
            await asyncio.sleep(1) # Broadcast rate
    except WebSocketDisconnect:
        print("Frontend disconnected websocket")
        
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
