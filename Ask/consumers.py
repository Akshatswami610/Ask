import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from .models import Chat
from django.db.models import Q


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        self.other_username = self.scope["url_route"]["kwargs"]["username"]

        # Create deterministic room name (user1_user2)
        self.room_group_name = f"chat_{min(self.user.username, self.other_username)}_{max(self.user.username, self.other_username)}"

        # Join group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        '''# ✅ Fetch last 50 messages safely
        last_messages = await self.get_last_messages()
        for msg in last_messages:
            await self.send(text_data=json.dumps({
                "message": msg["message"],
                "username": msg["sender__username"],
                "timestamp": msg["timestamp"].isoformat()
            }))'''

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data.get("message")

        if not message:
            return

        sender = self.user
        receiver = await self.get_user(self.other_username)

        # ✅ Save message safely
        await self.save_message(sender, receiver, message)

        # Broadcast to group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message,
                "username": sender.username,
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            "message": event["message"],
            "username": event["username"]
        }))

    # --- DB methods (wrapped in sync_to_async) ---

    @database_sync_to_async
    def get_last_messages(self):
        try:
            other_user = User.objects.get(username=self.other_username)
        except User.DoesNotExist:
            return []

        qs = Chat.objects.filter(
            Q(sender=self.user, receiver=other_user) |
            Q(sender=other_user, receiver=self.user)
        ).select_related("sender").order_by("-timestamp")[:50]

        # Return as list of dicts
        return list(qs.values("message", "sender__username", "timestamp"))[::-1]

    @database_sync_to_async
    def save_message(self, sender, receiver, message):
        return Chat.objects.create(sender=sender, receiver=receiver, message=message)

    @database_sync_to_async
    def get_user(self, username):
        return User.objects.get(username=username)
