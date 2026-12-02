from pathlib import Path

MODEL_FILE = Path(__file__).parent / "yolov8m.pt"

# if ultralytics is not installed the server still runs, it just sees nothing
try:
    from ultralytics import YOLO
    model = YOLO(str(MODEL_FILE))
except ImportError:
    model = None

# YOLO knows 80 COCO classes, we only care about these three
COCO_TO_ITEM = {"cell phone": "phone", "bottle": "bottle", "cup": "cup"}
# bigger input size helps with small things on the desk (tested, see evidence)
IMG_SIZE = 1280
# below 55% we got false hits, e.g. my headphones counted as a phone
MIN_CONFIDENCE = 0.55


def detect(frame):
    if model is None:
        return []
    result = model(frame, imgsz=IMG_SIZE, verbose=False)[0]
    width = frame.shape[1]
    best = {}
    for box in result.boxes:
        name = result.names[int(box.cls)]
        conf = float(box.conf)
        if name not in COCO_TO_ITEM or conf < MIN_CONFIDENCE:
            continue
        item = COCO_TO_ITEM[name]
        x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
        # keep only the most confident box per item. x = centre of the box, 0..1
        if item not in best or conf > best[item]["conf"]:
            best[item] = {"item": item, "x": (x1 + x2) / 2 / width,
                          "conf": conf, "box": (x1, y1, x2, y2)}
    return list(best.values())
