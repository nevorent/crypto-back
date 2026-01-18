import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.core.security import validate_token
from app.services.websocket_manager import manager


router = APIRouter()
    
@router.websocket("/")
async def websocket_endpoint(websocket: WebSocket):
    # Accept the connection immediately
    await websocket.accept()

    user_id = None

    try:
        # Wait for the first message containing the token
        raw_data = await websocket.receive_text()
        data = json.loads(raw_data)

        if data.get("type") == "auth":
            token = data.get("token")
            user_id = await validate_token(token)

            if not user_id:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return
            
            # Token is valid
            manager.active_connections[user_id] = websocket

            await websocket.send_json({"status": "authenticated"})

        else:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        
        while True:
            await websocket.receive_text()  

    except WebSocketDisconnect:
        if user_id:
            manager.disconnect(user_id)
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
    
