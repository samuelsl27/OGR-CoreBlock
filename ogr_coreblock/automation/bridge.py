# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The channel between the window of a program and its MCP server (spec 017, RF-22 to RF-31,
RF-55).

The window opens a channel local to the operating system — a named pipe on Windows, a Unix socket
elsewhere — with the standard library (``multiprocessing.connection``): no port, no network call
(RF-22, principle 9). Who connects proves a random key of 32 bytes first, new each time the window
opens its channel (an HMAC challenge, RF-23). The address, the key, the process and the version are
in a discovery file in the folder of the user's settings, readable by the user alone where the file
system allows it (RF-24). The MCP server reads it on every call: with a window that answers, the
call goes to the window; without one, to the server's own workspace (RF-30).

Protocol 1, the one the two programs speak today: JSON, one per message: ``{"hello": 1}``,
``{"op": name, "kwargs": {...}}`` or ``{"cancel": project_id}``; the answer ``{"ok": true,
"result": ...}`` or ``{"ok": false, "error": {"said": ..., "path": ...}}``. Bytes travel as
``{"__bytes__": base64}``; infinity and NaN as JSON's ``Infinity`` and ``NaN`` (both ends are the
same program). Only the standard library: no Qt, no SDK of MCP.
"""

from __future__ import annotations

import base64
import getpass
import hashlib
import inspect
import json
import os
import secrets
import sys
import tempfile
import threading
from multiprocessing.connection import Client, Listener
from pathlib import Path
from typing import Any, Callable

from .calls import Words, call
from .messages import FieldError, Messages, ProjectError, Said, said_of
from .program import Program

PROTOCOL = 1
#: RF-22, RF-26: the only families of a channel; a discovery file naming another is no window
FAMILIES = ("AF_PIPE", "AF_UNIX")
#: RF-29 (R8): the longest message either side takes by default
MAX_BYTES = 256 * 1024 * 1024

Handler = Callable[[dict], Any]


# ------------------------------------------------------------ where


def settings_folder(program: Program) -> Path:
    """The folder of the user's settings where the window announces its channel (RF-24):
    ``OGR_SETTINGS_DIR`` when it is set (the tests point it at a folder of their own), else the
    user's folder of application data, named after the program's title (its name on Linux)."""

    override = os.environ.get("OGR_SETTINGS_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / program.title
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / program.title
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / program.name


def discovery_path(program: Program) -> Path:
    """The discovery file of ``program`` (``<name>-bridge.json``)."""

    return settings_folder(program) / f"{program.name}-bridge.json"


def _user_tag() -> str:
    try:
        who = getpass.getuser()
    except Exception:  # noqa: BLE001  (no user name: one tag for the machine)
        who = "user"
    return hashlib.sha256(who.encode("utf-8")).hexdigest()[:12]


def new_address(program: Program) -> tuple[str, str]:
    """(address, family) of a new channel (RF-22), unique to it: a channel closed and another opened in
    the same process never share an address, so a client cannot reach what is left of the first."""

    stem = f"{program.name}-{_user_tag()}-{os.getpid()}-{secrets.token_hex(4)}"
    if sys.platform == "win32":
        return rf"\\.\pipe\{stem}", "AF_PIPE"
    return str(Path(tempfile.gettempdir()) / f"{stem}.sock"), "AF_UNIX"


# ------------------------------------------------------------ the messages


def _to_wire(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray)):
        return {"__bytes__": base64.b64encode(bytes(value)).decode("ascii")}
    if isinstance(value, dict):
        return {str(k): _to_wire(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_wire(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _from_wire(value: Any) -> Any:
    if isinstance(value, dict):
        if set(value) == {"__bytes__"}:
            return base64.b64decode(value["__bytes__"])
        return {k: _from_wire(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_wire(v) for v in value]
    return value


def encode(message: dict) -> bytes:
    """A message as it travels (RF-28): bytes in base64, paths as texts, non-finite numbers as JSON's
    ``Infinity`` and ``NaN``."""

    return json.dumps(_to_wire(message), ensure_ascii=False, default=str).encode("utf-8")


def decode(data: bytes) -> dict:
    return _from_wire(json.loads(data.decode("utf-8")))


def error_to_wire(error: BaseException, program: Program) -> dict:
    """An error as it travels: its message in the form of the API and the path of its field; any
    other exception as ``api.internal`` of the operation «bridge» (RF-28, RF-31)."""

    if isinstance(error, ProjectError):
        return {"said": error.said.as_dict(), "path": getattr(error, "path", None)}
    said = program.messages.say("api.internal", operation="bridge", kind=type(error).__name__, detail=str(error))
    return {"said": said.as_dict(), "path": None}


def _known(message: dict, messages: Messages) -> bool:
    return message.get("code") in messages and all(_known(v, messages) for v in message.get("said", {}).values())


def _readable(said: Said) -> bool:
    try:
        said.english
    except (KeyError, IndexError, ValueError, AttributeError):
        return False
    return True


def error_from_wire(data: dict, program: Program) -> ProjectError:
    """The error ``data`` brought, as the same error: a :class:`FieldError` when it brings a path,
    the program's error otherwise (RF-28). One whose code (or the code of a message inside it) this
    side does not know, or whose fields its template does not find — a window and a server of
    different versions —, is ``api.internal`` with the operation «bridge», the code received as the
    kind and the English received as the detail (R1)."""

    messages = program.messages
    message = data.get("said") or {}
    said = said_of(message, messages) if _known(message, messages) else None
    if said is None or not _readable(said):
        said = messages.say("api.internal", operation="bridge", kind=str(message.get("code")),
                            detail=str(message.get("message", "")))
    if data.get("path"):
        return FieldError(said, data["path"])
    return program.error(said)


# ------------------------------------------------------------ the window's side


class BridgeServer:
    """The channel of a window of ``program``: ``handler(request)`` answers each request
    (``{"op", "kwargs"}`` or ``{"cancel"}``) from a thread of the channel; the window's side hands
    it to its own thread and waits. The hello is answered here (RF-27). ``max_bytes`` is the
    longest request it takes (RF-29)."""

    def __init__(self, program: Program, handler: Handler, max_bytes: int = MAX_BYTES) -> None:
        self.program = program
        self.handler = handler
        self.max_bytes = max_bytes
        self.address, self.family = new_address(program)
        self.authkey = secrets.token_bytes(32)
        self._listener: Listener | None = None
        self._thread: threading.Thread | None = None
        self._closed = threading.Event()

    def start(self) -> None:
        """Open the channel and write the discovery file (RF-24)."""

        if self.family == "AF_UNIX" and Path(self.address).exists():
            Path(self.address).unlink()
        self._listener = Listener(self.address, family=self.family, authkey=self.authkey)
        self._thread = threading.Thread(target=self._accept, name=f"{self.program.name}-bridge", daemon=True)
        self._thread.start()
        path = discovery_path(self.program)
        path.parent.mkdir(parents=True, exist_ok=True)
        info = {"protocol": PROTOCOL, "address": self.address, "family": self.family, "authkey": self.authkey.hex(),
                "pid": os.getpid(), "version": self.program.version, "title": self.program.title}
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # the user's alone
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(info))

    def close(self) -> None:
        """Close the channel; the discovery file goes only if it is this process's (RF-25)."""

        self._closed.set()
        path = discovery_path(self.program)
        try:
            if path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("pid") == os.getpid():
                path.unlink()
        except (OSError, ValueError):
            pass
        if self._listener is not None:
            # Wake the accept that waits, so its thread ends. Never from this thread: a named pipe has a
            # spare instance while the accept waits on another, and a client that reaches the spare waits
            # for a challenge nobody sends (3 closes in 100 on the development PC; it hung the suite).
            # Closing the listener takes the spare away, and a second client then reaches the instance
            # the accept waits on.
            self._wake(0.25)
            try:
                self._listener.close()
            except OSError:
                pass
            if self._thread is not None and self._thread.is_alive():
                self._wake()
            self._listener = None

    def _wake(self, seconds: float = 2.0) -> None:
        def connect():
            try:
                Client(self.address, family=self.family, authkey=self.authkey).close()
            except Exception:  # noqa: BLE001  (the listener closed under it, or the accept already ended)
                pass

        waker = threading.Thread(target=connect, name=f"{self.program.name}-bridge-close", daemon=True)
        waker.start()
        waker.join(seconds)
        if self._thread is not None:
            self._thread.join(seconds)

    def _accept(self) -> None:
        listener = self._listener
        while not self._closed.is_set():
            try:
                connection = listener.accept()
            except Exception:  # noqa: BLE001  (RF-23: a peer that does not know the key, or the listener closed)
                if self._closed.is_set():
                    return
                continue
            if self._closed.is_set():
                connection.close()
                return
            threading.Thread(target=self._serve, args=(connection,), name=f"{self.program.name}-bridge-call",
                             daemon=True).start()

    def hello(self) -> dict:
        return {"protocol": PROTOCOL, "pid": os.getpid(), "version": self.program.version,
                "title": self.program.title}

    def _serve(self, connection) -> None:
        try:
            while True:
                try:
                    data = connection.recv_bytes(self.max_bytes)
                except EOFError:
                    return
                except OSError as error:
                    # RF-29: longer than the channel takes (it can no longer be read), or broken
                    try:
                        connection.send_bytes(encode({"ok": False, "error": error_to_wire(error, self.program)}))
                    except OSError:
                        pass
                    return
                try:
                    request = decode(data)
                    if "hello" in request:
                        answer = {"ok": True, "result": self.hello()}
                    else:
                        answer = {"ok": True, "result": self.handler(request)}
                except BaseException as error:  # noqa: BLE001  (RF-31: every failure goes back said)
                    answer = {"ok": False, "error": error_to_wire(error, self.program)}
                connection.send_bytes(encode(answer))
        except OSError:
            return
        finally:
            connection.close()


# ------------------------------------------------------------ the MCP server's side


def read_discovery(program: Program) -> dict | None:
    """The discovery file of ``program`` when it can be read, is of this protocol and names a pipe or
    a Unix socket (RF-26); else None."""

    try:
        info = json.loads(discovery_path(program).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(info, dict) or info.get("protocol") != PROTOCOL or info.get("family") not in FAMILIES:
        return None
    return info


class BridgeClient:
    """A window found by its discovery file: each call on a connection of its own; ``max_bytes`` is
    the longest answer it takes (RF-29)."""

    def __init__(self, info: dict, program: Program, max_bytes: int = MAX_BYTES) -> None:
        self.info = info
        self.program = program
        self.max_bytes = max_bytes

    def _exchange(self, message: dict) -> Any:
        connection = Client(self.info["address"], family=self.info["family"],
                            authkey=bytes.fromhex(self.info["authkey"]))
        try:
            connection.send_bytes(encode(message))
            answer = decode(connection.recv_bytes(self.max_bytes))
        finally:
            connection.close()
        if answer.get("ok"):
            return answer.get("result")
        raise error_from_wire(answer.get("error") or {}, self.program)

    def hello(self) -> dict:
        return self._exchange({"hello": PROTOCOL})

    def call(self, op: str, /, **kwargs: Any) -> Any:
        return self._exchange({"op": op, "kwargs": kwargs})

    def cancel(self, project_id: str | None = None) -> None:
        """Ask the window to stop what the channel computes for ``project_id`` (all, without one)."""

        try:
            self._exchange({"cancel": project_id})
        except (OSError, EOFError, ProjectError):
            pass


def find_window(program: Program, max_bytes: int = MAX_BYTES) -> BridgeClient | None:
    """The window of ``program`` that answers the hello, by its discovery file, or None (RF-26)."""

    info = read_discovery(program)
    if info is None:
        return None
    client = BridgeClient(info, program, max_bytes)
    try:
        client.hello()
    except Exception:  # noqa: BLE001  (a window gone, or one that does not know the key: none)
        return None
    return client


class Router:
    """Where a call of the MCP server goes (RF-30): to the window when one answers (unless
    ``window`` is False), else to the server's own ``workspace``, one call at a time.

    With ``words``, a call on the own workspace to an operation that takes the program's
    translator argument gets it; a call to the window never does: the window writes in its own
    language, and a function cannot travel (RF-55, anomaly A2)."""

    def __init__(self, program: Program, workspace: Any, window: bool = True, local: Callable | None = None,
                 words: Words | None = None, max_bytes: int = MAX_BYTES) -> None:
        self.program = program
        self.workspace = workspace
        self.window = window
        self.words = words
        self.max_bytes = max_bytes
        self.lock = threading.RLock()
        self._local = local or self._call

    def _call(self, name: str, /, **kwargs: Any) -> Any:
        return call(self.program, self.workspace, name, **kwargs)

    def target(self) -> BridgeClient | None:
        """The window the next call goes to, or None for the own workspace."""

        return find_window(self.program, self.max_bytes) if self.window else None

    def _with_words(self, name: str, kwargs: dict) -> dict:
        argument = self.program.translator_argument
        operation = self.program.operations.get(name)
        if self.words is None or argument is None or operation is None or argument in kwargs:
            return kwargs
        if argument not in inspect.signature(operation).parameters:
            return kwargs
        return {**kwargs, argument: self.words}

    def call(self, name: str, /, **kwargs: Any) -> Any:
        window = self.target()
        if window is not None:
            return window.call(name, **kwargs)
        with self.lock:
            return self._local(name, **self._with_words(name, kwargs))

    def call_local(self, name: str, /, **kwargs: Any) -> Any:
        """``name`` on the own workspace, whatever window there is (a job that already chose)."""

        with self.lock:
            return self._local(name, **self._with_words(name, kwargs))

    def status(self) -> dict:
        """Where the next call goes: ``{"target": "window" | "server", "window": hello or None}``."""

        window = self.target()
        if window is None:
            return {"target": "server", "window": None}
        return {"target": "window", "window": window.hello()}
