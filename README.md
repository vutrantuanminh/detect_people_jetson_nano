# People In/Out Counter — Jetson Nano

An AI-powered system for counting people coming in and out, running on NVIDIA Jetson Nano hardware.
The system uses a camera to detect people, tracks them in real-time (Centroid Tracker), and counts the number of people crossing a virtual line. Additionally, it provides a Flask-based Web Dashboard for live camera monitoring and statistics viewing.

## Key Features

- **Person Detection:** Optimized YOLOv5 (`yolov5n.pt`) to run smoothly on Jetson Nano.
- **Object Tracking:** Uses the Centroid Tracker algorithm to track the movement of each person in the frame.
- **In/Out Counting:** Sets a boundary line (can be vertical or horizontal) to accurately count people crossing it.
- **Web Dashboard:** Monitors the camera live via MJPEG stream and views real-time statistics (using Flask).
- **Data Storage:** Saves statistics to an SQLite Database, including captured images when a crossing event occurs.

## Directory Structure

- `main.py`: The main program loop (handles camera, AI inference, and people counting).
- `config.py`: Configuration file for important parameters (Camera, Model, Line Position, Dashboard, etc.).
- `detector.py`: Class that handles the YOLOv5 model for object detection.
- `tracker.py`: Class that handles the Centroid Tracker to assign IDs to detected persons.
- `counter.py`: Logic for handling line crossing to count In/Out events.
- `database.py`: Handles SQLite storage (statistics and event logs).
- `dashboard/`: Contains the source code for the Web Dashboard (Flask, HTML, CSS, image storage).
  - `static/images/events/`: Directory to store images captured during events.

## Installation Guide

### Hardware Requirements
- NVIDIA Jetson Nano (2GB/4GB)
- USB Camera or an available Video file.

### Environment Setup
Make sure you have installed the required libraries:

```bash
pip install -r requirements.txt
```

*(Note: You also need to download the `yolov5n.pt` model and configure the YOLOv5 directory in the `config.py` file)*

## Usage Guide

Start the system and enable the Dashboard:

```bash
python3 main.py --dashboard
```

Once running successfully, you can access the Web Dashboard at: `http://<YOUR_MACHINE_IP>:5000` (or `http://localhost:5000`).

Other customizable parameters in `config.py` include:
- Camera source, frame resolution
- Line orientation `LINE_AXIS` (vertical `x` or horizontal `y`), line position `LINE_POSITION`
- AI parameters (`CONFIDENCE_THRESHOLD`, `DEVICE`)
- Tracking thresholds (`MAX_DISAPPEARED`, `MAX_MATCH_DISTANCE`)
