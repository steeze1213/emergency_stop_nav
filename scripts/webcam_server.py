# Windows webcam -> HTTP MJPEG stream server
# Run: python webcam_server.py
# Access: http://localhost:8080/stream
#
# Install: pip install flask opencv-python

from flask import Flask, Response
import cv2
import threading
import time

app = Flask(__name__)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

latest_frame = None
frame_lock = threading.Lock()

def capture_loop():
    global latest_frame
    while True:
        ret, frame = cap.read()
        if ret:
            with frame_lock:
                latest_frame = frame
        time.sleep(1/30)

threading.Thread(target=capture_loop, daemon=True).start()

def generate_frames():
    while True:
        with frame_lock:
            frame = latest_frame.copy() if latest_frame is not None else None
        if frame is None:
            time.sleep(0.01)
            continue
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        time.sleep(1/15)

@app.route('/stream')
def stream():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/')
def index():
    return '<html><body style="margin:0;background:#000;"><img src="/stream" style="width:100%;"></body></html>'

if __name__ == '__main__':
    print("="*50)
    print("Webcam stream server")
    print("Resolution: 640x480, Stream: 15 FPS")
    print("Browser: http://localhost:8080")
    print("="*50)
    app.run(host='0.0.0.0', port=8080, threaded=True)
