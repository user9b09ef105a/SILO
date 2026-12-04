from channels.generic.websocket import AsyncJsonWebsocketConsumer

class DeskConsumer(AsyncJsonWebsocketConsumer):
    group_name = "silo_desk_events"

    async def connect(self):
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json({"type": "hello", "state": "connected"})

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if content.get("type") == "ping":
            await self.send_json({"type": "pong"})

    async def desk_event(self, event):
        await self.send_json(event["payload"])
