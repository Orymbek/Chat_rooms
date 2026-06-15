import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Room, Message, Assignment, Answer

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"room_{self.room_id}"
        self.user = self.scope["user"]

        if not self.user.is_authenticated:
            await self.close()
            return

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        action_type = data.get("type")  
        text_content = data.get("text")

        if not text_content:
            return

        if action_type == "message":

            saved_msg = await self.save_chat_message(text_content)
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "broadcast_event",
                    "payload": {
                        "type": "message",
                        "username": saved_msg["username"],
                        "text": saved_msg["text"],
                        "created_at": saved_msg["created_at"]
                    }
                }
            )

        elif action_type == "assignment":
            saved_assign = await self.save_assignment(text_content)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "broadcast_event",
                    "payload": {
                        "type": "assignment",
                        "assignment_id": saved_assign["id"],
                        "text": saved_assign["text"],
                        "created_at": saved_assign["created_at"]
                    }
                }
            )

        elif action_type == "answer":
            assignment_id = data.get("assignment_id")
            if not assignment_id:
                return
            saved_ans = await self.save_answer(assignment_id, text_content)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "broadcast_event",
                    "payload": {
                        "type": "answer",
                        "assignment_id": assignment_id,
                        "student": saved_ans["student"],
                        "text": saved_ans["text"],
                        "created_at": saved_ans["created_at"]
                    }
                }
            )


    async def broadcast_event(self, event):
        await self.send(text_data=json.dumps(event["payload"]))

    @database_sync_to_async
    def save_chat_message(self, text):
        msg = Message.objects.create(room_id=self.room_id, user=self.user, text=text)
        return {"username": msg.user.username, "text": msg.text, "created_at": str(msg.created_at)}

    @database_sync_to_async
    def save_assignment(self, text):
        assign = Assignment.objects.create(room_id=self.room_id, text=text)
        return {"id": assign.id, "text": assign.text, "created_at": str(assign.created_at)}

    @database_sync_to_async
    def save_answer(self, assignment_id, text):
        ans = Answer.objects.create(assignment_id=assignment_id, student=self.user, text=text)
        return {"student": ans.student.username, "text": ans.text, "created_at": str(ans.created_at)}