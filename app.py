import json
import time
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory

import camera

app = Flask(__name__)
# the tests set this to False so they run without a webcam
USE_CAMERA = True

ITEMS = ["phone", "bottle", "cup"]
BASE = Path(__file__).parent
MEMORY_FILE = BASE / "last_seen.json"
PHOTOS = BASE / "photos"

# history only lives in memory, last_seen is also saved to a file so it survives a restart
events = []
motion = False


def load_memory():
    if MEMORY_FILE.exists():
        return json.loads(MEMORY_FILE.read_text())
    return {}


def save_memory():
    MEMORY_FILE.write_text(json.dumps(last_seen, indent=2))


last_seen = load_memory()


# x goes from 0 (left of the photo) to 1 (right). the webcam faces me,
# so its left is my right, that's why it's 180 minus
def angle_for(x):
    return round(180 - x * 180)


def remember(item, x, photo=None):
    last_seen[item] = {"t": time.time(), "x": x, "photo": photo}
    save_memory()


# the camera sees the same cup every 0.5 s. only count it as news (new photo + history row)
# if it moved more than 10% of the picture or the last entry is older than a minute
def camera_saw(item, x, photo):
    old = last_seen.get(item)
    news = (old is None or abs(old["x"] - x) > 0.1 or time.time() - old["t"] > 60)
    if news:
        remember(item, x, photo)
        log("webcam", "SEEN " + item, "photo saved", "x=%.2f -> %d deg" % (x, angle_for(x)))
    else:
        old["t"] = time.time()
        save_memory()
    return news


def log(device, event, action, outcome):
    entry = {
        "id": len(events) + 1,
        "time": time.strftime("%H:%M:%S"),
        "device": device,
        "event": event,
        "action": action,
        "outcome": outcome,
    }
    events.append(entry)
    print("EVENT", entry)
    return entry


def answer_for(item):
    seen = last_seen.get(item)
    if seen is None:
        return {"found": False}
    return {
        "found": True,
        "angle": angle_for(seen["x"]),
        "seen": time.strftime("%H:%M", time.localtime(seen["t"])),
        "ago_s": int(time.time() - seen["t"]),
        "photo": seen["photo"],
    }


@app.post("/api/find")
def find():
    data = request.get_json(silent=True)
    if data is None or data.get("item") not in ITEMS:
        return jsonify({"error": "Send JSON like {\"item\": \"phone\"}"}), 400
    item = data["item"]
    answer = answer_for(item)
    if answer["found"]:
        action = "servo -> %d deg, green LED" % answer["angle"]
        outcome = "found (seen %s)" % answer["seen"]
    else:
        action = "red LED"
        outcome = "never seen"
    log(data.get("device", "unknown"), "FIND " + item, action, outcome)
    return jsonify(answer)


@app.post("/api/motion")
def motion_event():
    global motion
    data = request.get_json(silent=True)
    if data is None or data.get("state") not in ("start", "stop"):
        return jsonify({"error": "Send JSON like {\"state\": \"start\"}"}), 400
    motion = data["state"] == "start"
    if USE_CAMERA:
        if motion:
            camera.start(camera_saw, PHOTOS)
        else:
            camera.stop()
    action = "camera watching" if motion else "camera: last look, then off"
    entry = log(data.get("device", "unknown"), "MOTION " + data["state"], action, "ok")
    return jsonify(entry), 201


# test route: pretend the camera saw something (used by the dashboard test buttons)
@app.post("/api/seen")
def seen_test():
    data = request.get_json(silent=True)
    if data is None or data.get("item") not in ITEMS:
        return jsonify({"error": "Send JSON like {\"item\": \"phone\", \"x\": 0.25}"}), 400
    x = float(data.get("x", 0.5))
    if not 0 <= x <= 1:
        return jsonify({"error": "x must be between 0 and 1"}), 400
    remember(data["item"], x)
    log(data.get("device", "dashboard-test"), "SEEN " + data["item"],
        "saved last-seen", "x=%.2f -> %d deg" % (x, angle_for(x)))
    return jsonify(answer_for(data["item"])), 201


@app.get("/api/items")
def items():
    return jsonify({item: answer_for(item) for item in ITEMS})


@app.get("/api/events")
def get_events():
    return jsonify(events)


@app.get("/api/status")
def status():
    return jsonify({"motion": motion, "events": len(events)})


@app.get("/photos/<path:name>")
def photo(name):
    return send_from_directory(PHOTOS, name)


@app.get("/")
def home():
    if (BASE / "templates" / "index.html").exists():
        return render_template("index.html")
    return "Rewind backend is running. The dashboard (templates/index.html) is not built yet."


if __name__ == "__main__":
    PHOTOS.mkdir(exist_ok=True)
    # 0.0.0.0 so the simulated ESP32 can reach it, not only this laptop
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
