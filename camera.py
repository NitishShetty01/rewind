import threading
import time

import cv2

import detector

watching = False
# seconds between two looks. YOLOv8m needs a moment per frame anyway
LOOK_EVERY = 0.5


def start(report, photos_dir):
    global watching
    if watching:
        return
    watching = True
    # own thread, otherwise Flask would be stuck until the camera stops
    threading.Thread(target=watch, args=(report, photos_dir), daemon=True).start()


def stop():
    global watching
    watching = False


def watch(report, photos_dir):
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cam.isOpened():
        print("CAMERA: no webcam found")
        return
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    print("CAMERA: on", "(detector ready)" if detector.model else "(detector NOT installed)")
    # the first frames are dark while the webcam adjusts, throw them away
    for _ in range(10):
        cam.read()
    try:
        while True:
            # after motion stops we still take one last look, then stop
            last_look = not watching
            # grab() drops the old buffered frame so read() gives a fresh one
            cam.grab()
            ok, frame = cam.read()
            if ok:
                look(frame, report, photos_dir)
            if last_look:
                break
            time.sleep(LOOK_EVERY)
    finally:
        cam.release()
        print("CAMERA: off")


def look(frame, report, photos_dir):
    found = detector.detect(frame)
    if not found:
        return
    name = time.strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"
    news = [report(f["item"], f["x"], "/photos/" + name) for f in found]
    # only save a photo if app.py says something actually changed
    if not any(news):
        return
    for f in found:
        x1, y1, x2, y2 = f["box"]
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 0), 2)
        cv2.putText(frame, "%s %.0f%%" % (f["item"], f["conf"] * 100), (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0), 2)
    cv2.putText(frame, name[:-4], (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.imwrite(str(photos_dir / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
