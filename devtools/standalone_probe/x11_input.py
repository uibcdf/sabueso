"""Deliver bounded native input to this experiment's private Xvfb display only."""

import ctypes
import json
import os
import sys

event = json.loads(sys.argv[1])
if event["display"] != os.environ["DISPLAY"] or not event["display"].startswith(":"):
    raise SystemExit("Unexpected experiment display")

keys = {
    "enter": (0xFF0D,),
    "zoom_in": (0xFFE3, ord("=")),
    "zoom_in_plus": (0xFFE3, 0xFFE1, ord("=")),
    "zoom_out": (0xFFE3, ord("-")),
    "zoom_reset": (0xFFE3, ord("0")),
}
xlib = ctypes.CDLL("libX11.so.6")
xtest = ctypes.CDLL("libXtst.so.6")
xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
xlib.XOpenDisplay.restype = ctypes.c_void_p
xlib.XFlush.argtypes = [ctypes.c_void_p]
xlib.XCloseDisplay.argtypes = [ctypes.c_void_p]
display = xlib.XOpenDisplay(event["display"].encode())
if not display:
    raise SystemExit("Owned X display is unavailable")
try:
    if event["kind"] == "focus":
        window = int(event["window"], 16)
        if window <= 1:
            raise ValueError("Expected the native experiment window")
        xlib.XSetInputFocus.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_ulong,
        ]
        xlib.XSetInputFocus(display, window, 2, 0)
    elif event["kind"] == "click":
        x, y = round(event["x"]), round(event["y"])
        if not (0 <= x < 1600 and 0 <= y < 1000):
            raise ValueError("Input outside the fixed experiment viewport")
        xtest.XTestFakeMotionEvent.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_ulong,
        ]
        xtest.XTestFakeButtonEvent.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_int,
            ctypes.c_ulong,
        ]
        xtest.XTestFakeMotionEvent(display, -1, x, y, 0)
        xtest.XTestFakeButtonEvent(display, 1, 1, 0)
        xtest.XTestFakeButtonEvent(display, 1, 0, 0)
    elif event["kind"] in keys:
        xlib.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        xlib.XKeysymToKeycode.restype = ctypes.c_uint
        xtest.XTestFakeKeyEvent.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_int,
            ctypes.c_ulong,
        ]
        codes = [xlib.XKeysymToKeycode(display, key) for key in keys[event["kind"]]]
        if not all(codes):
            raise ValueError("A test key is unavailable on the experiment display")
        for code in codes:
            xtest.XTestFakeKeyEvent(display, code, 1, 0)
        for code in reversed(codes):
            xtest.XTestFakeKeyEvent(display, code, 0, 0)
    else:
        raise ValueError("Unknown native input")
    xlib.XFlush(display)
finally:
    xlib.XCloseDisplay(display)
