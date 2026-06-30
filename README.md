# 🌸 Flora Gesture

A real-time hand gesture recognition web app that blooms animated flowers on your webcam feed based on hand gestures. Built with Flask, OpenCV, and MediaPipe.

## Features

- **Real-time hand tracking** using MediaPipe's hand landmark detection
- **Gesture recognition** for four distinct hand poses: Pinch, Open Palm, Peace Sign, and Thumbs Up
- **Animated flower bloom effect** with smooth easing animation (scale + fade-in) rendered directly onto the video stream
- **Live video streaming** to the browser via Flask's multipart response streaming
- **Cooldown and gesture-state tracking** to prevent repeated triggers while a gesture is held

## Gesture Map

| Gesture | Flower |
|---|---|
|  Pinch | Tulip |
|  Open Palm | Lily |
|  Peace | Rose |
|  Thumbs Up | Sunflower |

## Tech Stack

- **Backend:** Python, Flask
- **Computer Vision:** OpenCV, MediaPipe
- **Frontend:** HTML, CSS
- **Image Processing:** NumPy (for alpha-blended PNG overlays)

## How It Works

1. The webcam feed is captured frame-by-frame using OpenCV.
2. Each frame is processed through MediaPipe's hand landmark model to detect 21 key points on the hand.
3. A custom geometric algorithm classifies the hand pose into one of four gestures based on finger positions relative to joints.
4. When a new gesture is detected, a flower PNG (with transparency) is alpha-blended onto the frame at the fingertip location, with an eased animation that scales and fades the flower in over ~1.8 seconds.
5. The processed frames are streamed to the browser as an MJPEG stream via a Flask route.

## Setup & Installation

> **Note:** MediaPipe requires Python 3.9–3.11 (it does not yet support the latest Python releases). Use a virtual environment with a compatible Python version.

```bash
# Clone the repository
git clone https://github.com/Nupurjoshi19/Flora-Gesture.git
cd Flora-Gesture

# Create and activate a virtual environment (Python 3.11 recommended)
py -3.11 -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Then open `http://127.0.0.1:5000` in your browser and allow webcam access.

## Project Structure

```
Flora-Gesture/
├── app.py                 # Flask app, hand tracking, gesture logic, image overlay
├── requirements.txt        # Python dependencies
├── templates/
│   └── index.html          # Frontend UI
└── assets/                 # Flower PNG images (tulip, lily, rose, sunflower)
```

## Future Improvements

- Add more gesture types and flower variations
- Support multi-hand simultaneous gestures
- Add a "garden" mode that persists multiple blooms across the session
- Deploy with a production WSGI server (e.g., Gunicorn) instead of Flask's dev server

## License

This project is open source and available for personal and educational use.
