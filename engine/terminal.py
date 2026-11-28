"""Terminal control: ANSI/VT setup, colour detection, non-blocking key input, clean restore."""
import os
import re
import shutil
import sys
import atexit

IS_WIN = os.name == "nt"
if IS_WIN:
    import ctypes
    import msvcrt
else:
    import select
    import termios
    import tty

_ESC_SEQ = re.compile(r"\x1b(\[[0-9;?]*[A-Za-z~]|O.)")


class Terminal:
    def __init__(self, color_mode=None):
        self.color_mode = color_mode or self.detect_color()
        self.active = False
        self._old_attrs = None
        self._timer_raised = False

    # ---- capabilities ---------------------------------------------------------
    @staticmethod
    def detect_color():
        env = os.environ
        if env.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
            return "truecolor"
        term = env.get("TERM", "")
        if "truecolor" in term or "direct" in term:
            return "truecolor"
        if IS_WIN:
            if env.get("WT_SESSION") or env.get("TERM_PROGRAM") or env.get("ConEmuANSI") == "ON":
                return "truecolor"
            try:
                if sys.getwindowsversion().build >= 15063:   # Win10 Creators Update has 24-bit VT
                    return "truecolor"
            except Exception:
                pass
            return "16"
        if "256" in term:
            return "256"
        return "16" if term in ("", "dumb", "linux", "vt100") else "256"

    def size(self):
        s = shutil.get_terminal_size((100, 32))
        return s.columns, s.lines

    # ---- lifecycle -------------------------------------------------------------
    def enter(self):
        if self.active:
            return
        if IS_WIN:
            self._enable_windows_vt()
        else:
            try:
                self._old_attrs = termios.tcgetattr(sys.stdin.fileno())
                tty.setcbreak(sys.stdin.fileno())
            except Exception:
                self._old_attrs = None
        self.active = True
        atexit.register(self.exit)
        # alt screen, hide cursor, disable auto-wrap, clear
        self.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[0m\x1b[2J")

    def exit(self):
        if not self.active:
            return
        self.active = False
        self.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        if IS_WIN:
            if self._timer_raised:
                try:
                    ctypes.windll.winmm.timeEndPeriod(1)
                except Exception:
                    pass
        elif self._old_attrs is not None:
            try:
                termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self._old_attrs)
            except Exception:
                pass

    def __enter__(self):
        self.enter()
        return self

    def __exit__(self, *exc):
        self.exit()
        return False

    def _enable_windows_vt(self):
        try:
            k32 = ctypes.windll.kernel32
            k32.SetConsoleOutputCP(65001)
            handle = k32.GetStdHandle(-11)
            mode = ctypes.c_uint32()
            if k32.GetConsoleMode(handle, ctypes.byref(mode)):
                k32.SetConsoleMode(handle, mode.value | 0x0001 | 0x0004)  # PROCESSED | VT
        except Exception:
            os.system("")                         # classic trick that also enables VT
        try:
            ctypes.windll.winmm.timeBeginPeriod(1)  # 1 ms sleep resolution -> steady 30 FPS
            self._timer_raised = True
        except Exception:
            pass

    # ---- I/O ------------------------------------------------------------------
    def write(self, s):
        data = s.encode("utf-8", "replace")
        try:
            out = sys.stdout.buffer
            out.write(data)
            out.flush()
        except AttributeError:
            sys.stdout.write(s)
            sys.stdout.flush()

    def poll_keys(self):
        """Return a list of pressed keys (lower-case characters) without blocking."""
        keys = []
        if IS_WIN:
            while msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("\x00", "\xe0"):
                    msvcrt.getwch()               # swallow arrow/function key code
                    continue
                keys.append(ch.lower())
        else:
            fd = sys.stdin.fileno()
            try:
                while select.select([fd], [], [], 0)[0]:
                    data = os.read(fd, 64)
                    if not data:
                        break
                    text = _ESC_SEQ.sub("", data.decode("utf-8", "ignore"))
                    keys.extend(c.lower() for c in text if c != "\x1b")
            except (OSError, ValueError):
                pass
        return keys
