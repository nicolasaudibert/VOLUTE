"""
Debug Log
Copies the console output of a debug session to a file, so that it survives
when the application was started without a terminal: by double-click on
Windows, from the applications menu on Linux, or as a macOS bundle.

The file sits in the system's usual place for logs (see log_dir). Each debug
session rewrites it, the previous session's file being kept beside it.
"""

import faulthandler
import os
import platform
import sys
import time
from pathlib import Path

LOG_NAME = "volute_debug.log"
PREVIOUS_LOG_NAME = "volute_debug.previous.log"

# The open log file once start() has run, None before
_log_file = None


def log_dir():
    """Return the directory the debug log is written to:
    ~/Library/Logs/VOLUTE on macOS, %LOCALAPPDATA%\\VOLUTE\\Logs on Windows,
    $XDG_STATE_HOME/volute (by default ~/.local/state/volute) elsewhere."""
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Logs" / "VOLUTE"
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or str(home / "AppData" / "Local")
        return Path(base) / "VOLUTE" / "Logs"
    base = os.environ.get("XDG_STATE_HOME") or str(home / ".local" / "state")
    return Path(base) / "volute"


def log_path():
    """Return the path of the current session's debug log"""
    return log_dir() / LOG_NAME


def is_active():
    """Whether the console output is being copied to the debug log"""
    return _log_file is not None


class _Tee:
    """Stream writing to the original console stream, when there is one, and
    to the log file. Each write is flushed to the file, so that a crash loses
    nothing already printed."""

    def __init__(self, stream, log_file):
        self._stream = stream
        self._log_file = log_file

    def write(self, text):
        if self._stream is not None:
            try:
                self._stream.write(text)
            except Exception:
                pass
        try:
            self._log_file.write(text)
            self._log_file.flush()
        except Exception:
            pass
        return len(text)

    def flush(self):
        if self._stream is not None:
            try:
                self._stream.flush()
            except Exception:
                pass

    def isatty(self):
        return False

    def __getattr__(self, name):
        # encoding, errors, fileno… come from the console stream when there is one
        if self._stream is None:
            raise AttributeError(name)
        return getattr(self._stream, name)


def start(version=None):
    """Start copying stdout and stderr to the debug log, and return its path.

    Does nothing on later calls. Returns None when the log cannot be created;
    the session then goes on with console output only.
    """
    global _log_file
    if _log_file is not None:
        return log_path()

    path = log_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            os.replace(path, path.parent / PREVIOUS_LOG_NAME)
        _log_file = open(path, "w", encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"Debug log could not be created at {path}: {e}")
        _log_file = None
        return None

    _log_file.write(
        f"VOLUTE {version or ''} debug log, {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Platform: {platform.platform()}\n"
        f"Python: {sys.version.split()[0]} ({sys.executable})\n"
        f"Arguments: {sys.argv[1:]}\n"
        + "=" * 50 + "\n")
    _log_file.flush()

    sys.stdout = _Tee(sys.stdout, _log_file)
    sys.stderr = _Tee(sys.stderr, _log_file)
    # A crash in native code (Qt, PyTorch) ends the process without a Python
    # traceback: faulthandler writes the stack of every thread to the log
    faulthandler.enable(file=_log_file, all_threads=True)

    print(f"Debug log: {path}")
    return path
