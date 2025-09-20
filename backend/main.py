from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.websockets import WebSocketState
from typing import List, Dict, Set
import asyncio
import uvicorn

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="frontend"), name="static")

# --- In-memory state ---
user_count = 0
active_connections: Set[WebSocket] = set()
waiting_users: List[Dict] = []
paired_users: Dict[WebSocket, WebSocket] = {}
user_tags: Dict[WebSocket, List[str]] = {}
collab_status: Dict[WebSocket, bool] = {}
user_profile_pic: Dict[WebSocket, str] = {}
drawing_collage: List[str] = []  # List of data URLs

@app.get("/")
def get_index():
    return FileResponse("frontend/index.html")

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    global user_count
    user_count += 1
    active_connections.add(ws)
    try:
        # Home page user counter only
        if ws.query_params.get("counter") == "1":
            while True:
                await ws.send_json({"type": "user_count", "data": user_count})
                await asyncio.sleep(2)
        # Main chat/draw logic
        tags = ws.query_params.get("tags", "")
        tags = [t.strip().lower() for t in tags.split(",") if t.strip()]
        user_tags[ws] = tags
        collab_status[ws] = False
        user_profile_pic[ws] = ''
        # Try to pair
        paired = False
        for other in waiting_users:
            if other["tags"] and set(tags) & set(other["tags"]):
                paired_users[ws] = other["ws"]
                paired_users[other["ws"]] = ws
                waiting_users.remove(other)
                await ws.send_json({"type": "paired", "tags": list(set(tags) & set(other["tags"]))})
                await other["ws"].send_json({"type": "paired", "tags": list(set(tags) & set(other["tags"]))})
                paired = True
                break
        if not paired:
            waiting_users.append({"ws": ws, "tags": tags})
            await ws.send_json({"type": "waiting"})
        # Main loop
        while True:
            data = await ws.receive_text()
            try:
                import json
                msg = json.loads(data)
            except Exception:
                continue
            if msg.get("type") == "profile_pic":
                user_profile_pic[ws] = msg["data"]
            elif msg.get("type") == "message":
                partner = paired_users.get(ws)
                if partner and partner.application_state == WebSocketState.CONNECTED:
                    await partner.send_json({"type": "message", "data": msg["data"], "profile_pic": user_profile_pic.get(ws, '')})
            elif msg.get("type") == "drawing":
                if msg["data"] not in drawing_collage:
                    drawing_collage.append(msg["data"])
                partner = paired_users.get(ws)
                if partner and partner.application_state == WebSocketState.CONNECTED:
                    await partner.send_json({"type": "drawing", "data": msg["data"], "profile_pic": user_profile_pic.get(ws, '')})
            elif msg.get("type") == "draw":
                partner = paired_users.get(ws)
                if partner and partner.application_state == WebSocketState.CONNECTED:
                    await partner.send_json({"type": "draw", "data": msg["data"]})
            elif msg.get("type") == "collab":
                collab_status[ws] = bool(msg["data"])
                partner = paired_users.get(ws)
                if partner and partner.application_state == WebSocketState.CONNECTED:
                    await partner.send_json({"type": "collab", "data": bool(msg["data"])})
            elif msg.get("type") == "get_collage":
                await ws.send_json({"type": "collage", "data": drawing_collage})
    except WebSocketDisconnect:
        user_count -= 1
        active_connections.discard(ws)
        if ws in paired_users:
            partner = paired_users.pop(ws, None)
            if partner and partner.application_state == WebSocketState.CONNECTED:
                await partner.send_json({"type": "disconnect"})
                paired_users.pop(partner, None)
        waiting_users[:] = [u for u in waiting_users if u["ws"] != ws]
        user_tags.pop(ws, None)
        collab_status.pop(ws, None)
        user_profile_pic.pop(ws, None)
    except Exception:
        pass
    finally:
        if ws in active_connections:
            active_connections.discard(ws)
        user_tags.pop(ws, None)
        collab_status.pop(ws, None)
        user_profile_pic.pop(ws, None)

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
