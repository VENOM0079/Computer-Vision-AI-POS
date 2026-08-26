import cv2
import json
import time
import asyncio
import websockets
from websockets.exceptions import ConnectionClosed
from ultralytics import YOLO

# Configuration
YOLO_MODEL_PATH = 'yolov8n.pt' # Target for ONNX/TensorRT export in prod (e.g., 'model.engine')
WEBSOCKET_URI = 'ws://localhost:8000/ws/pos/'
CONFIDENCE_THRESHOLD = 0.85
DEBOUNCE_FRAMES = 5
CAMERA_INDEX = 0

class CVWorker:
    def __init__(self):
        self.model = YOLO(YOLO_MODEL_PATH)
        self.detection_history = {} # class_id -> consecutive frames seen
        self.last_added_time = {}   # class_id -> timestamp (prevents rapid re-adds)
        
    async def send_detection(self, websocket, class_id):
        current_time = time.time()
        
        # Cooldown period of 3 seconds per item class to prevent duplicate cart spam
        if class_id in self.last_added_time:
            if current_time - self.last_added_time[class_id] < 3.0:
                return
                
        self.last_added_time[class_id] = current_time
        
        # In a real setup, we might hit an API or Redis directly, 
        # but here we broadcast through Django Channels WebSocket endpoint
        message = {
            'action': 'cv_detection',
            'item': {
                'yolo_class_id': class_id,
                'confidence': float(CONFIDENCE_THRESHOLD),
                'timestamp': current_time
            }
        }
        
        try:
            await websocket.send(json.dumps(message))
            print(f"[+] Broadcasted detection: Class {class_id}")
        except ConnectionClosed:
            print("[-] Connection lost while sending detection.")

    async def process_video_stream(self):
        cap = cv2.VideoCapture(CAMERA_INDEX)
        
        # Connect to the Django Channels WebSocket
        async with websockets.connect(WEBSOCKET_URI) as websocket:
            print("[+] Connected to POS WebSocket. Starting Inference Worker.")
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Run YOLOv8 Inference
                results = self.model(frame, verbose=False)
                
                # Track what was detected in the *current* frame
                current_frame_detections = set()
                
                for r in results:
                    boxes = r.boxes
                    for box in boxes:
                        conf = box.conf[0].item()
                        cls = int(box.cls[0].item())
                        
                        if conf >= CONFIDENCE_THRESHOLD:
                            current_frame_detections.add(cls)
                
                # --- DEBOUNCE FILTER LOGIC ---
                
                # 1. Reset counters for items NOT in the current frame
                for cls in list(self.detection_history.keys()):
                    if cls not in current_frame_detections:
                        self.detection_history[cls] = 0
                
                # 2. Increment counters for items IN the current frame
                for cls in current_frame_detections:
                    self.detection_history[cls] = self.detection_history.get(cls, 0) + 1
                    
                    # 3. Trigger condition: Item seen for N consecutive frames
                    if self.detection_history[cls] >= DEBOUNCE_FRAMES:
                        await self.send_detection(websocket, cls)
                        
                        # Reset counter to avoid continuous triggering in the next immediate frame
                        self.detection_history[cls] = 0
                
                # Optional: Show debug window (disable in headless production)
                # cv2.imshow('POS Vision Worker', results[0].plot())
                # if cv2.waitKey(1) & 0xFF == ord('q'):
                #     break
                
                # Yield control back to event loop to allow networking I/O
                await asyncio.sleep(0.01)
                
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    worker = CVWorker()
    asyncio.run(worker.process_video_stream())
