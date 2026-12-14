"""Per-monitor gamma ramps through XRandR (libX11 + libXrandr via ctypes).

Software brightness and colour temperature are combined into a single ramp,
    out[i] = i / (n - 1) * brightness * white_point(T)[channel],
so neither setting overrides the other and the order of changes does not matter.
"""

import ctypes
import ctypes.util
import os

_Time = ctypes.c_ulong
_XID = ctypes.c_ulong


class _XRRScreenResources(ctypes.Structure):
    _fields_ = [
        ("timestamp", _Time),
        ("configTimestamp", _Time),
        ("ncrtc", ctypes.c_int),
        ("crtcs", ctypes.POINTER(_XID)),
        ("noutput", ctypes.c_int),
        ("outputs", ctypes.POINTER(_XID)),
        ("nmode", ctypes.c_int),
        ("modes", ctypes.c_void_p),
    ]


class _XRROutputInfo(ctypes.Structure):
    # Leading fields only: just crtc and name are read.
    _fields_ = [
        ("timestamp", _Time),
        ("crtc", _XID),
        ("name", ctypes.c_char_p),
        ("nameLen", ctypes.c_int),
    ]


class _XRRCrtcGamma(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.c_int),
        ("red", ctypes.POINTER(ctypes.c_ushort)),
        ("green", ctypes.POINTER(ctypes.c_ushort)),
        ("blue", ctypes.POINTER(ctypes.c_ushort)),
    ]


def _load(name, fallback):
    path = ctypes.util.find_library(name) or fallback
    return ctypes.CDLL(path)


class GammaController:
    """One X server connection for the lifetime of the program."""

    def __init__(self):
        self.available = False
        self.error = None
        self._dpy = None
        try:
            if os.environ.get("XDG_SESSION_TYPE") == "wayland":
                raise RuntimeError("Wayland session - X11 gamma is not supported")
            self._x11 = _load("X11", "libX11.so.6")
            self._xrr = _load("Xrandr", "libXrandr.so.2")
            self._setup_prototypes()
            self._dpy = self._x11.XOpenDisplay(None)
            if not self._dpy:
                raise RuntimeError("Cannot open X display")
            self._root = self._x11.XDefaultRootWindow(self._dpy)
            self.available = True
        except (OSError, AttributeError, RuntimeError) as e:
            self.error = str(e)

    def _setup_prototypes(self):
        x, r = self._x11, self._xrr
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XDefaultRootWindow.restype = _XID
        x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        x.XCloseDisplay.argtypes = [ctypes.c_void_p]

        r.XRRGetScreenResourcesCurrent.restype = ctypes.POINTER(_XRRScreenResources)
        r.XRRGetScreenResourcesCurrent.argtypes = [ctypes.c_void_p, _XID]
        r.XRRFreeScreenResources.argtypes = [ctypes.POINTER(_XRRScreenResources)]
        r.XRRGetOutputInfo.restype = ctypes.POINTER(_XRROutputInfo)
        r.XRRGetOutputInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_XRRScreenResources), _XID]
        r.XRRFreeOutputInfo.argtypes = [ctypes.POINTER(_XRROutputInfo)]
        r.XRRGetCrtcGammaSize.restype = ctypes.c_int
        r.XRRGetCrtcGammaSize.argtypes = [ctypes.c_void_p, _XID]
        r.XRRAllocGamma.restype = ctypes.POINTER(_XRRCrtcGamma)
        r.XRRAllocGamma.argtypes = [ctypes.c_int]
        r.XRRSetCrtcGamma.argtypes = [ctypes.c_void_p, _XID, ctypes.POINTER(_XRRCrtcGamma)]
        r.XRRFreeGamma.argtypes = [ctypes.POINTER(_XRRCrtcGamma)]

    def _crtc_for_output(self, output_name):
        res = self._xrr.XRRGetScreenResourcesCurrent(self._dpy, self._root)
        if not res:
            return None
        try:
            for i in range(res.contents.noutput):
                info = self._xrr.XRRGetOutputInfo(self._dpy, res, res.contents.outputs[i])
                if not info:
                    continue
                try:
                    name = info.contents.name.decode(errors="replace")
                    if name == output_name:
                        return info.contents.crtc or None   # 0 = output switched off
                finally:
                    self._xrr.XRRFreeOutputInfo(info)
        finally:
            self._xrr.XRRFreeScreenResources(res)
        return None

    def set(self, output_name, brightness=1.0, rgb=(1.0, 1.0, 1.0)):
        """brightness 0..1, rgb = channel multipliers 0..1. Returns True on success."""
        if not self.available:
            return False
        crtc = self._crtc_for_output(output_name)
        if not crtc:
            return False
        size = self._xrr.XRRGetCrtcGammaSize(self._dpy, crtc)
        if size < 2:
            return False
        gamma = self._xrr.XRRAllocGamma(size)
        if not gamma:
            return False
        try:
            b = max(0.0, min(1.0, brightness))
            mr, mg, mb = (max(0.0, min(1.0, c)) * b * 65535.0 for c in rgb)
            g = gamma.contents
            for i in range(size):
                t = i / (size - 1)
                g.red[i] = int(t * mr + 0.5)
                g.green[i] = int(t * mg + 0.5)
                g.blue[i] = int(t * mb + 0.5)
            self._xrr.XRRSetCrtcGamma(self._dpy, crtc, gamma)
            self._x11.XSync(self._dpy, 0)
        finally:
            self._xrr.XRRFreeGamma(gamma)
        return True

    def close(self):
        if self._dpy:
            self._x11.XCloseDisplay(self._dpy)
            self._dpy = None
            self.available = False
