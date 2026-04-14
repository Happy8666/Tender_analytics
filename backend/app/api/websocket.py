import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import async_session
from app.models.user import User
from app.models.chat import Chat, Message
from app.services.auth_service import auth_service
from app.services.search_orchestrator import orchestrator

ws_router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)

    async def send_event(self, client_id: str, event: dict):
        ws = self.active_connections.get(client_id)
        if ws:
            await ws.send_json(event)

manager = ConnectionManager()

@ws_router.websocket("/search/{client_id}")
async def websocket_search(websocket: WebSocket, client_id: str, token: str = Query(None)):
    """
    WebSocket для real-time поиска с авторизацией и сохранением в историю.
    """
    # 1. AUTH: Проверяем токен
    try:
        user_id = auth_service.verify_token_manually(token) # Need to add this helper
        if not user_id:
            await websocket.close(code=4001)
            return
    except Exception:
        await websocket.close(code=4001)
        return

    await manager.connect(websocket, client_id)
    conversation_history = []

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            msg_type = message.get("type", "search")
            query = message.get("query", "")

            # 2. DB: Инициализация чата, если это первое сообщение
            async with async_session() as db:
                chat_result = await db.execute(select(Chat).where(Chat.id == client_id))
                chat = chat_result.scalar_one_or_none()
                
                if not chat:
                    chat = Chat(
                        id=client_id,
                        user_id=int(user_id),
                        title=query[:100] if query else "Новый поиск"
                    )
                    db.add(chat)
                    await db.commit()
                
                # Сохраняем сообщение пользователя
                user_msg = Message(
                    chat_id=client_id,
                    role="user",
                    content=query
                )
                db.add(user_msg)
                await db.commit()

            conversation_history.append({"role": "user", "content": query})

            if msg_type == "search":
                final_summary = ""
                final_contractors = []
                
                async for event in orchestrator.process_query(query, conversation_history):
                    await manager.send_event(client_id, event)

                    if event["type"] == "result":
                        final_summary = event["data"].get("summary", "")
                        final_contractors = event["data"].get("contractors", [])
                    elif event["type"] == "chat_reply":
                        final_summary = event.get("message", "")

                # 3. DB: Сохраняем ответ ассистента в конце
                if final_summary:
                    async with async_session() as db:
                        asst_msg = Message(
                            chat_id=client_id,
                            role="assistant",
                            content=final_summary,
                            result_json={"contractors": final_contractors} if final_contractors else None
                        )
                        db.add(asst_msg)
                        await db.commit()
                        
                        conversation_history.append({"role": "assistant", "content": final_summary})

            # ... Keep other msg_types if needed, adapting to DB ...

    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        print(f"WS ERROR: {e}")
        import traceback
        traceback.print_exc()
        manager.disconnect(client_id)