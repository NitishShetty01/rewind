# Rewind - "Where did I leave it?"

I lose my phone on my own desk more often than I'd like to admit. So for the Computer and Media Lab group project, Balraj and I built Rewind: a webcam keeps an eye on the desk and remembers where it last saw my phone, my bottle and my cup. When I press a button on the ESP32, a small servo arm points to where the item was, and a buzzer and an LED tell me if it was found.

## How it works

1. A PIR motion sensor on the ESP32 notices that someone is at the desk and tells my laptop.
2. The laptop turns on the webcam. A pretrained YOLOv8m model looks for a phone, a bottle or a cup about twice a second. When it finds one, the server saves the time, the position in the picture and a photo.
3. Later I press Phone, Bottle or Cup on the ESP32. It asks the laptop, and if the item was seen, the servo turns towards it, the green LED lights up and it beeps. If not, the red LED lights up.
4. A small web dashboard shows the last photo of each item and a history of everything that happened (time, device, event, action, outcome).

```
 ESP32 (Wokwi, MicroPython)          Laptop (Python, Flask)                 Browser
 buttons, PIR  --- HTTP + JSON --->  app.py  (API, logic, memory, history)  <--- every 2 s ---  dashboard
 servo, LEDs, buzzer  <-- answer --  camera.py + detector.py (webcam + YOLO)                  (HTML/CSS/JS)
```

The ESP32 doesn't decide anything itself. It only sends what happened and shows the answer. All the rules are in `app.py`, which also made it easy to test.

## Who did what

We split the work by the four roles from the lecture, two each.

| | Roles | Files |
|---|---|---|
| Me (Nitish) | Hardware and input processing, communication and application logic | `esp32/` (buttons with debouncing, PIR, WiFi, HTTP, servo, LEDs, buzzer), `app.py` (Flask API, last-seen memory, history) |
| Balraj Singh Babra | Output and user interaction, testing and integration | `camera.py`, `detector.py` (webcam, object detection, photos), `templates/` and `static/` (dashboard), `test_app.py` |

## What you need

- Windows, macOS or Linux with Python 3.12 or newer
- A webcam
- VS Code with the Wokwi extension. The free licence is enough: press F1 and run "Wokwi: Request a New License".

All Python packages are in `requirements.txt`: flask, requests, pytest, opencv-python, ultralytics, pyserial and mpremote.

## Install

In the project folder:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

(On macOS/Linux it's `.venv/bin/python` instead of `.venv\Scripts\python`.)

The first time the server starts, ultralytics downloads the model file `yolov8m.pt` (about 50 MB) on its own, so you need internet once.

## Run it

1. Start the server and leave the window open:
   ```powershell
   .venv\Scripts\python app.py
   ```
   Wait for `Running on http://127.0.0.1:5000`, then open http://127.0.0.1:5000 for the dashboard.

2. Open the `esp32` folder in VS Code, press F1 and run "Wokwi: Start Simulator". Wait until the Wokwi terminal shows `>>>`.

3. In a VS Code terminal, copy the program onto the simulated ESP32:
   ```powershell
   ..\.venv\Scripts\python upload.py
   ```
   When it says `Rewind ready!` it's running.

4. Put an item on the desk where the webcam can see it (standing up, not in your hand). Click the PIR sensor in Wokwi and choose "Simulate Motion". The yellow LED shows the camera is on. After a few seconds the photo shows up on the dashboard.

5. Press Phone, Bottle or Cup in Wokwi. The servo points, the LED lights up and a new row appears in the history.

You can also test the server without Wokwi or a webcam with the test buttons on the dashboard.

## Configuration

There isn't much to set up, but these are the values you might want to change:

| Setting | File | Default | What it does |
|---|---|---|---|
| `SERVER` | `esp32/main.py` | `http://host.wokwi.internal:5000` | Where the ESP32 sends its requests. Inside Wokwi, `host.wokwi.internal` is the laptop. With a real ESP32 you'd put the laptop's IP here. |
| `WIFI_SSID` | `esp32/main.py` | `Wokwi-GUEST` | Wokwi's simulated WiFi, no password |
| `BUTTON_PINS`, `PIR_PIN`, ... | `esp32/main.py` | see file | Have to match the wiring in `esp32/diagram.json` |
| `USE_CAMERA` | `app.py` | `True` | Set to `False` to run the server without a webcam |
| `MIN_CONFIDENCE` | `detector.py` | `0.55` | How sure YOLO has to be before something counts |
| `IMG_SIZE` | `detector.py` | `1280` | Image size for YOLO. Smaller is faster but misses small items |
| port | `esp32/wokwi.toml` | `4000` | Serial port that `upload.py` uses to talk to the simulator |

No passwords or API keys are needed anywhere.

## Tests

```powershell
.venv\Scripts\python -m pytest -q
```

These test the server on its own (no webcam, no Wokwi): finding an item that was never seen, finding one that was seen, wrong requests getting a 400, motion updating the history, and the camera only logging real changes.

## If something doesn't work

| Problem | Fix |
|---|---|
| `Could not reach the server` in Wokwi | `app.py` isn't running, start it again (step 1) |
| `upload.py` says the ESP32 didn't answer | Restart the simulator with the green button, wait for `>>>`, run it again |
| Buttons do nothing | After every simulator restart you have to run `upload.py` again |
| Nothing happens in Wokwi | The simulator pauses when its tab isn't visible, so keep it on screen |
| Item isn't detected | Use normal white light, put the item down standing up, not too close to the camera |

## Some decisions we made

- WiFi and HTTP instead of a serial cable, so the ESP32 works like a real wireless device and the server can be tested on its own.
- YOLOv8m with 1280 px input and a 55% cut-off. We tried the smaller models first, but they kept missing the cup on our desk, and with a lower cut-off my headphones were detected as a phone.
- A bottle instead of a TV remote, because the pretrained model couldn't reliably recognise our remote.

## Built with

MicroPython on the ESP32, Python with Flask, OpenCV and Ultralytics YOLOv8, HTML, CSS and JavaScript for the dashboard, pytest, and Wokwi for the simulation.
