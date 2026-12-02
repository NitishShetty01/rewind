import subprocess
import sys
import time

import serial

# Wokwi opens the ESP32's serial port here (see wokwi.toml)
PORT = "rfc2217://localhost:4000"


def send_keys(keys, show_for=0.0):
    with serial.serial_for_url(PORT, baudrate=115200, timeout=0.2) as ser:
        ser.write(keys)
        end = time.time() + show_for
        output = b""
        while time.time() < end:
            output += ser.read(256)
        return output.decode(errors="replace")


print("1) Waking the ESP32 up...")
# Ctrl+C twice stops whatever is running, Ctrl+B gives the normal >>> prompt
answer = send_keys(b"\x03\x03\x02\r\n", show_for=1.5)
if ">>>" not in answer:
    print("   The ESP32 did not answer. Is the simulator running and its tab visible?")
    print("   Fix: click the green restart button in Wokwi, wait for '>>>', try again.")
    sys.exit(1)
print("   OK, it answered with >>>")

print("2) Copying main.py onto the ESP32...")
subprocess.run(
    [sys.executable, "-m", "mpremote", "connect", "port:" + PORT,
     "fs", "cp", "main.py", ":main.py"],
    check=True,
)

print("3) Soft reset (Ctrl+D) so MicroPython runs main.py...")
print(send_keys(b"\x02\x04", show_for=3.0))
print("Done. Look for 'Rewind ready!' above and in the Wokwi terminal.")
