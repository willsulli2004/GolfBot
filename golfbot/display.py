"""A screen for Chrome where there is none, and a way to look at it from another computer.

The image has Xvfb (a virtual display), x11vnc and noVNC. The LXC has no screen.
"""
import os
import socket
import subprocess
import time

DISPLAY = ":99"
SCREEN = "1920x1080x24"  # the window size undetected-chromedriver gives Chrome
VNC_PORT = 5900
NOVNC_FILES = "/usr/share/novnc"


def wait_until(ready, what, seconds=10):
    end = time.monotonic() + seconds
    while not ready():
        if time.monotonic() > end:
            raise RuntimeError("%s did not start within %d s" % (what, seconds))
        time.sleep(0.1)


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def start_display():
    """Start Xvfb unless there is a display already. Returns the processes started."""
    if os.environ.get("DISPLAY"):
        return []
    xvfb = subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", SCREEN, "-nolisten", "tcp"])
    wait_until(lambda: os.path.exists("/tmp/.X11-unix/X" + DISPLAY[1:]), "Xvfb")
    os.environ["DISPLAY"] = DISPLAY
    return [xvfb]


def start_viewer(port):
    """Show the display in a web page on `port` (noVNC). Returns the processes started."""
    vnc = subprocess.Popen(["x11vnc", "-display", os.environ["DISPLAY"], "-rfbport", str(VNC_PORT),
                            "-localhost", "-forever", "-shared", "-nopw", "-quiet"])
    wait_until(lambda: port_open(VNC_PORT), "x11vnc")
    web = subprocess.Popen(["websockify", "--web", NOVNC_FILES, str(port),
                            "127.0.0.1:%d" % VNC_PORT],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_until(lambda: port_open(port), "noVNC")
    return [vnc, web]
