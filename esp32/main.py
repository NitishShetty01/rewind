import network
import requests
from machine import Pin, PWM
from time import sleep_ms, ticks_ms, ticks_diff, ticks_add

BUTTON_PINS = {"phone": 4, "bottle": 16, "cup": 17}
PIR_PIN = 13
GREEN_PIN, RED_PIN, YELLOW_PIN = 18, 21, 22
BUZZER_PIN = 23
SERVO_PIN = 25

DEBOUNCE_MS = 50
RESULT_SHOW_MS = 4000
SERVO_REST = 90
SERVO_MIN_US = 544
SERVO_MAX_US = 2400
VOLUME = 16000

WIFI_SSID = "Wokwi-GUEST"
SERVER = "http://host.wokwi.internal:5000"
DEVICE = "wokwi-esp32"

SOUND_FOUND = [(880, 100), (0, 60), (1175, 180)]
SOUND_NOT_FOUND = [(330, 450)]


class Button:

    def __init__(self, gpio):
        self.pin = Pin(gpio, Pin.IN, Pin.PULL_UP)
        self.last_reading = self.pin.value()
        self.stable = self.last_reading
        self.last_change = ticks_ms()

    def pressed(self, now):
        reading = self.pin.value()
        if reading != self.last_reading:
            self.last_reading = reading
            self.last_change = now
        if ticks_diff(now, self.last_change) >= DEBOUNCE_MS and reading != self.stable:
            self.stable = reading
            return reading == 0
        return False


class Servo:

    def __init__(self, gpio):
        self.pwm = PWM(Pin(gpio), freq=50)

    def angle(self, degrees):
        degrees = max(0, min(180, degrees))
        pulse_us = SERVO_MIN_US + (SERVO_MAX_US - SERVO_MIN_US) * degrees / 180
        self.pwm.duty_ns(int(pulse_us * 1000))


class Buzzer:

    def __init__(self, gpio):
        self.pwm = PWM(Pin(gpio), freq=1000, duty_u16=0)
        self.notes = []
        self.index = None
        self.started = 0

    def play(self, notes, now):
        self.notes = notes
        self.index = 0
        self.started = now
        self._sound(notes[0][0])

    def update(self, now):
        if self.index is None:
            return
        if ticks_diff(now, self.started) >= self.notes[self.index][1]:
            self.index += 1
            self.started = now
            if self.index >= len(self.notes):
                self.pwm.duty_u16(0)
                self.index = None
            else:
                self._sound(self.notes[self.index][0])

    def _sound(self, freq):
        if freq == 0:
            self.pwm.duty_u16(0)
        else:
            self.pwm.freq(freq)
            self.pwm.duty_u16(VOLUME)


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(WIFI_SSID, "")
    print("Connecting to WiFi", end="")
    for _ in range(40):
        if wlan.isconnected():
            print(" OK, my IP:", wlan.ifconfig()[0])
            return True
        print(".", end="")
        sleep_ms(250)
    print(" FAILED - is the simulator's WiFi on?")
    return False


def post(path, data):
    data["device"] = DEVICE
    try:
        reply = requests.post(SERVER + path, json=data)
        answer = reply.json()
        reply.close()
        return answer
    except Exception as error:
        print("  Could not reach the server:", error)
        return None


def ask_laptop(item):
    answer = post("/api/find", {"item": item})
    if answer is None or "error" in answer:
        return {"found": False}
    return answer


def report_motion(state):
    print("MOTION", state)
    post("/api/motion", {"state": state})


buttons = {item: Button(gpio) for item, gpio in BUTTON_PINS.items()}
pir = Pin(PIR_PIN, Pin.IN)
green = Pin(GREEN_PIN, Pin.OUT, value=0)
red = Pin(RED_PIN, Pin.OUT, value=0)
yellow = Pin(YELLOW_PIN, Pin.OUT, value=0)
servo = Servo(SERVO_PIN)
buzzer = Buzzer(BUZZER_PIN)

servo.angle(SERVO_REST)
yellow.on()
connect_wifi()
yellow.off()
last_pir = 0
result_until = None

print("Rewind ready! Press Phone / Bottle / Cup, or click the PIR sensor.")

while True:
    now = ticks_ms()

    for item, button in buttons.items():
        if button.pressed(now):
            print("FIND", item)
            answer = ask_laptop(item)
            green.off()
            red.off()
            if answer.get("found"):
                print("  found, last seen", answer.get("seen"), "-> servo", answer["angle"])
                green.on()
                servo.angle(answer["angle"])
                buzzer.play(SOUND_FOUND, now)
            else:
                print("  never seen")
                red.on()
                servo.angle(SERVO_REST)
                buzzer.play(SOUND_NOT_FOUND, now)
            result_until = ticks_add(ticks_ms(), RESULT_SHOW_MS)

    if result_until is not None and ticks_diff(now, result_until) >= 0:
        green.off()
        red.off()
        servo.angle(SERVO_REST)
        result_until = None

    motion = pir.value()
    if motion != last_pir:
        yellow.value(motion)
        report_motion("start" if motion else "stop")
        last_pir = motion

    buzzer.update(now)

    sleep_ms(5)
