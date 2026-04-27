from fastapi import WebSocket, WebSocketDisconnect

class ConnectionManager:
    def __init__(self):
        self.active: dict[int, WebSocket] = {}
        self.typing: dict[int, set] = {}

    async def connect(self, user_id: int, ws: WebSocket):
        await ws.accept()
        self.active[user_id] = ws

    def disconnect(self, user_id: int):
        self.active.pop(user_id, None)

    async def send_message(self, sender_id: int, receiver_id: int, data: dict, username: str):
        ws = self.active.get(receiver_id)
        if ws:
            data["username"] = username
            await ws.send_json(data)

    async def send_typing(self, sender_id: int, receiver_id: int, typing: bool, username: str):
        ws = self.active.get(receiver_id)
        if ws: await ws.send_json({"type": "typing", "from": sender_id, "typing": typing, "username": username})

    async def send_signal(self, sender_id: int, receiver_id: int, data: dict):
        ws = self.active.get(receiver_id)
        if ws: await ws.send_json(data)

manager = ConnectionManager()
