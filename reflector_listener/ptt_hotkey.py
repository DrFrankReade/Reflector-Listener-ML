"""Win32 registration and physical hold state for a single global PTT shortcut."""

from dataclasses import dataclass
import sys
import threading


DEFAULT_PTT_HOTKEY = "Ctrl+Shift+Space"
_MODIFIERS = {"Ctrl": (0x0002, 0x11), "Shift": (0x0004, 0x10), "Alt": (0x0001, 0x12)}
_FUNCTION_KEYS = {f"F{n}": 0x6F + n for n in range(1, 25) if n != 12}
_KEYS = {
    **_FUNCTION_KEYS,
    **{key: ord(key) for key in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
    "Space": 0x20, "Tab": 0x09, "Enter": 0x0D,
    "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28,
    "Home": 0x24, "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
    "Insert": 0x2D, "Delete": 0x2E,
}
_KEY_NAMES = {name.casefold(): name for name in (*_MODIFIERS, *_KEYS)}
_VIRTUAL_KEYS = {code: name for name, code in _KEYS.items()}


@dataclass(frozen=True)
class PttShortcut:
    label: str
    modifiers: int
    key: int
    held_keys: tuple[int, ...]

    @classmethod
    def capture(cls, virtual_key: int, *, ctrl: bool, shift: bool, alt: bool):
        if virtual_key in (0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5):
            return None  # Wait for the main key when a modifier is pressed first.
        modifiers = [name for name, held in (("Ctrl", ctrl), ("Shift", shift), ("Alt", alt)) if held]
        return cls.parse("+".join([*modifiers, _VIRTUAL_KEYS.get(virtual_key, "")]))

    @classmethod
    def parse(cls, text: str):
        parts = text.split("+") if isinstance(text, str) else []
        parts = [_KEY_NAMES.get(part.strip().casefold()) for part in parts]
        if (not parts or parts[-1] not in _KEYS or len(set(parts)) != len(parts)
                or any(part not in _MODIFIERS for part in parts[:-1])
                or (len(parts) == 1 and parts[-1] not in _FUNCTION_KEYS)):
            raise ValueError("Enter a shortcut like Ctrl+Shift+Space, Ctrl+Alt+K, or F9. Windows reserves F12.")
        modifiers = [name for name in _MODIFIERS if name in parts[:-1]]
        key = _KEYS[parts[-1]]
        return cls("+".join([*modifiers, parts[-1]]), sum(_MODIFIERS[name][0] for name in modifiers),
                   key, (key, *(_MODIFIERS[name][1] for name in modifiers)))


class WindowsPttHotkey:
    """Wait on WM_HOTKEY off the Tk thread and expose the current hold's identity."""

    def __init__(self, shortcut: PttShortcut):
        if sys.platform != "win32":
            raise OSError("Global PTT shortcuts require Windows.")
        from ctypes import WinDLL, c_void_p
        from ctypes.wintypes import BOOL, HANDLE, LPCWSTR

        self.shortcut = shortcut
        self.hold = None
        self._error = None
        self._ready = threading.Event()
        kernel = WinDLL("kernel32", use_last_error=True)
        kernel.CreateEventW.argtypes = (c_void_p, BOOL, BOOL, LPCWSTR)
        kernel.CreateEventW.restype = HANDLE
        for name in ("SetEvent", "CloseHandle"):
            action = getattr(kernel, name)
            action.argtypes = (HANDLE,)
            action.restype = BOOL
        self._kernel = kernel
        self._stop = kernel.CreateEventW(None, True, False, None)
        if not self._stop:
            raise OSError("Could not start the global PTT listener.")
        self._thread = threading.Thread(target=self._listen, name="global-ptt", daemon=True)
        self._thread.start()
        self._ready.wait()
        if self._error is not None:
            self.close()
            raise OSError(self._error)

    def close(self):
        if self._stop:
            self._kernel.SetEvent(self._stop)
            self._thread.join()
            self._kernel.CloseHandle(self._stop)
            self._stop = None

    def _listen(self):
        from ctypes import POINTER, WinDLL, WinError, byref, c_int, c_short, get_last_error
        from ctypes.wintypes import BOOL, DWORD, HANDLE, HWND, MSG, UINT

        registered = False
        try:
            user = WinDLL("user32", use_last_error=True)
            user.RegisterHotKey.argtypes = (HWND, c_int, UINT, UINT)
            user.RegisterHotKey.restype = BOOL
            user.UnregisterHotKey.argtypes = (HWND, c_int)
            user.UnregisterHotKey.restype = BOOL
            user.PeekMessageW.argtypes = (POINTER(MSG), HWND, UINT, UINT, UINT)
            user.PeekMessageW.restype = BOOL
            user.MsgWaitForMultipleObjectsEx.argtypes = (DWORD, POINTER(HANDLE), DWORD, DWORD, DWORD)
            user.MsgWaitForMultipleObjectsEx.restype = DWORD
            user.GetAsyncKeyState.argtypes = (c_int,)
            user.GetAsyncKeyState.restype = c_short
            registered = bool(user.RegisterHotKey(None, 1, self.shortcut.modifiers | 0x4000, self.shortcut.key))
            if not registered:
                reason = WinError(get_last_error()).strerror
                self._error = f"Windows could not register {self.shortcut.label}. {reason}"
                return
            self._ready.set()

            def keys_are_down():
                return all(user.GetAsyncKeyState(key) & 0x8000 for key in self.shortcut.held_keys)

            handles = (HANDLE * 1)(self._stop)
            wm_hotkey, qs_hotkey, input_available = 0x0312, 0x0080, 0x0004
            message = MSG()
            # Settings can restore registration while the captured keys are still held.
            armed = not keys_are_down()
            while True:
                timeout = 12 if self.hold is not None or not armed else 0xFFFFFFFF
                result = user.MsgWaitForMultipleObjectsEx(1, handles, timeout, qs_hotkey, input_available)
                if result not in (1, 258):  # Queue input or timeout. 0 signals shutdown.
                    break
                if not keys_are_down():
                    self.hold = None
                    armed = True
                while user.PeekMessageW(byref(message), None, wm_hotkey, wm_hotkey, 1):
                    if armed and keys_are_down():
                        self.hold = object()
        except (OSError, AttributeError, TypeError) as exc:
            self._error = str(exc)
        finally:
            self.hold = None
            if registered:
                user.UnregisterHotKey(None, 1)
            self._ready.set()
