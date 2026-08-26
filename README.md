# AI Point of Sale (POS) System

A commercial-grade Point of Sale (POS) system integrated with real-time computer vision item detection using YOLOv8, Django Channels (WebSockets), and ESC/POS thermal printing.

## Architecture & Features
- **Real-Time Edge Vision Worker (`cv_worker.py`):** Uses YOLOv8 to detect products via a camera feed and pipes them to the backend in real-time. Includes a robust debouncing algorithm to prevent duplicate cart entries.
- **Touch-Optimized Kiosk SPA (`templates/index.html`):** A Single-Page Application built with Bootstrap 5. It enforces kiosk UX constraints (blocked context menus, fullscreen API, 64x64px touch targets) and dynamically updates via WebSockets.
- **WebSocket Backend (`consumers.py`):** A Django Channels asynchronous pub/sub architecture handling bidirectional terminal-to-worker communication.
- **Hardware Integration (`printer.py`):** Server-side receipt generation utilizing `python-escpos` to print to 80mm thermal printers over TCP/IP or USB, and trigger RJ11 cash drawers.

## Prerequisites
- Python 3.10+
- Redis Server (Required as the backing store for Django Channels)
- PostgreSQL
- A USB Webcam or IP Camera stream
- Optional: Network/USB ESC/POS Thermal Printer

## Quick Start (Docker)

To deploy the **Backend Server** (Django + WebSockets) via Docker:

1. Ensure Docker and Docker Compose are installed.
2. Build the Docker image:
   ```bash
   docker build -t ai-pos-backend .
   ```
3. Run the backend container (Ensure you have a Redis instance running and configured in your Django settings):
   ```bash
   docker run -d -p 8000:8000 ai-pos-backend
   ```

*Note: The Computer Vision worker (`cv_worker.py`) is designed to run on Edge hardware (e.g., an NVIDIA Jetson, or the local machine with direct camera/GPU access) and should typically be run outside of this specific backend container.*

## Manual Setup

If you prefer to run the system natively:

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Initialize Django (If not already scaffolded):**
   ```bash
   django-admin startproject pos_core .
   python manage.py startapp core
   ```
   *Move `models.py` and `consumers.py` into the `core` directory, and wire up `pos_core/asgi.py` for routing.*

3. **Start the ASGI Server (Daphne):**
   ```bash
   daphne pos_core.asgi:application --port 8000
   ```

4. **Start the Vision Worker:**
   In a separate terminal on the machine connected to your camera:
   ```bash
   python cv_worker.py
   ```

5. **Access the Touch Terminal:**
   Open your browser to `http://localhost:8000/` or serve `templates/index.html` via your Django views. Use the Full-Screen toggle to enter Kiosk mode.
