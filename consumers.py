import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)

class POSConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = 'pos_terminals'
        # Join room group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        await self.accept()
        logger.info(f"POS Terminal connected: {self.channel_name}")

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )
        logger.info(f"POS Terminal disconnected: {self.channel_name}")

    # Receive message from WebSocket (Frontend -> Backend)
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            if action == 'checkout':
                # Handle checkout logic (e.g., persist Transaction to DB)
                pass
            elif action == 'worker_auth':
                # Authenticate the CV worker if needed
                pass
                
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")

    # Receive message from group (CV Worker -> Backend -> Frontend)
    async def cv_detection(self, event):
        item_data = event['item']
        
        # Pipe the detection event down to the connected frontend clients
        await self.send(text_data=json.dumps({
            'type': 'detection',
            'item': item_data
        }))
