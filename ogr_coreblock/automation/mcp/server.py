# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The MCP server of a program: one tool per operation of its table, made from the operation (spec
017, RF-32 to RF-45, RF-55).

Each tool takes the signature of its operation — without the workspace and without what a call from
outside cannot give (the catalogue's ``hidden``) —, the project optional, the types of its parameters
(the SDK writes the schema from them) and a description: the text of the operation, the program's
line of units and its first example of the catalogue (RF-32, RF-33). Written from the operations,
the tools cannot drift from them, as hand-written ones can.

The calls go through :class:`~ogr_coreblock.automation.bridge.Router`: to the window of the program
when it is open, else to the server's own workspace (RF-30). The paths are taken from the working
folder; those written must stay inside it (RF-37 to RF-39). The long calls are jobs (RF-40). The
messages are written with the server's translator, which may change while it runs (RF-45). This
module imports the SDK of MCP; its package does not. No network: the protocol goes over stdio and
the channel with the window is local.
"""

from __future__ import annotations

import inspect
import json
import logging
import math
import sys
import types
import typing
from pathlib import Path
from typing import Annotated, Any, Callable, Optional

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from ..bridge import MAX_BYTES, Router
from ..calls import Words, error_info, same, translate
from ..jobs import CANCELLED, DONE, FAILED, KEEP_FINISHED, WAIT_SECONDS, Jobs
from ..messages import ProjectError
from ..program import Program, check_program
from .description import ServerDescription

#: RF-41: how long ``job_cancel`` waits for the job to stop
CANCEL_WAIT_SECONDS = 10.0


# ------------------------------------------------------------ the tools, unregistered


def json_safe(value: Any) -> Any:
    """``value`` as valid JSON (RF-43; RFC 8259 has no infinity nor NaN): infinity as «inf» or
    «-inf», NaN as null, bytes as «<n bytes>», the numbers and arrays of NumPy as Python's."""

    numpy = sys.modules.get("numpy")  # only when something loaded it: this module does not need it
    if numpy is not None:
        if isinstance(value, numpy.ndarray):
            return json_safe(value.tolist())
        if isinstance(value, numpy.generic):
            return json_safe(value.item())
    if isinstance(value, float):
        if math.isnan(value):
            return None
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return value
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    if isinstance(value, (bytes, bytearray)):
        return f"<{len(value)} bytes>"
    return value


def _clean(annotation: Any) -> Any:
    """A type a client can send: a path as a text (RF-32)."""

    if annotation is Path:
        return str
    if typing.get_origin(annotation) in (typing.Union, types.UnionType):
        args = tuple(dict.fromkeys(_clean(a) for a in typing.get_args(annotation)))
        result = args[0]
        for arg in args[1:]:
            result = result | arg
        return result
    return annotation


def _hints(operation: Callable) -> dict:
    try:
        return typing.get_type_hints(operation)
    except Exception:  # noqa: BLE001  (a hint only the type checker sees: the schema says Any)
        return {}


def _documented(program: Program, name: str, parameter: str) -> str:
    """The description of a parameter: the catalogue's, a pointer to the text of the operation that
    names it, or its name."""

    if parameter in program.catalog.parameters:
        return program.catalog.parameters[parameter]
    if f"``{parameter}``" in (program.operations[name].__doc__ or ""):
        return f"«{parameter}»: see the description of the tool."
    return f"«{parameter}»."


def tool_parameters(program: Program, name: str) -> list[inspect.Parameter]:
    """The parameters of the tool of operation ``name`` (RF-32, RF-35): those of the operation but the
    workspace and the hidden ones, with their types and descriptions; the project optional; an
    open-ended operation's one dictionary, named by the program."""

    operation = program.operations[name]
    hints = _hints(operation)
    out = []
    for parameter in list(inspect.signature(operation).parameters.values())[1:]:
        if parameter.name in program.catalog.hidden or parameter.kind is inspect.Parameter.VAR_POSITIONAL:
            continue
        if parameter.kind is inspect.Parameter.VAR_KEYWORD:
            if name in program.catalog.open_ended:
                key, text = program.catalog.open_ended[name]
                out.append(inspect.Parameter(key, inspect.Parameter.KEYWORD_ONLY, default=None,
                                             annotation=Annotated[Optional[dict[str, Any]], Field(description=text)]))
            continue
        hint = _clean(hints.get(parameter.name, Any))
        default = parameter.default
        if parameter.name == "project_id":
            hint, default = Optional[str], None
        annotation = Annotated[hint, Field(description=_documented(program, name, parameter.name))]
        if default is inspect.Parameter.empty:
            out.append(inspect.Parameter(parameter.name, inspect.Parameter.KEYWORD_ONLY, annotation=annotation))
            continue
        if default is None:
            annotation = Annotated[Optional[hint], Field(description=_documented(program, name, parameter.name))]
        out.append(inspect.Parameter(parameter.name, inspect.Parameter.KEYWORD_ONLY, annotation=annotation,
                                     default=list(default) if isinstance(default, tuple) else default))
    return out


def tool_description(program: Program, description: ServerDescription, name: str) -> str:
    """RF-33: the text of the operation, the line of units and its first example."""

    parts = [inspect.cleandoc(program.operations[name].__doc__ or name), description.units_line]
    example = program.catalog.first_example(name)
    if example is not None:
        parts.append("Example: " + json.dumps(example, ensure_ascii=False))
    return "\n\n".join(parts)


def _annotations(read_only: bool, destructive: bool | None = None) -> ToolAnnotations:
    """RF-34: read-only and idempotent, or not and destructive as declared; always of a closed world
    (R3: the SDK takes a missing ``openWorldHint`` as true)."""

    if read_only:
        return ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)
    if destructive is None:
        return ToolAnnotations(readOnlyHint=False, idempotentHint=False, openWorldHint=False)
    return ToolAnnotations(readOnlyHint=False, destructiveHint=destructive, openWorldHint=False)


class _WindowCancelled(Exception):
    """A long call to the window that came back ``compute.cancelled``: a cancel, not a failure."""


# ------------------------------------------------------------ what the tools share


class ServerState:
    """What the tools of a server share: the program, where the calls go, the jobs, the working
    folder and the translator; and ``own``, which registers a tool of the program (RF-42)."""

    def __init__(self, program: Program, description: ServerDescription, server: MCPServer, router: Router,
                 workdir: str | Path | None, words: Words | None, jobs: Jobs) -> None:
        self.program = program
        self.description = description
        self.server = server
        self.router = router
        self.workdir = (Path(workdir) if workdir else Path.cwd()).resolve()  # RF-37 (R13)
        self.jobs = jobs
        self.registered: list[str] = []
        self.log = logging.getLogger(f"{program.name.replace('-', '_')}.mcp")
        self.words = words

    @property
    def words(self) -> Words:
        """The translator of the messages (RF-45); setting it (None: English) changes the next answer
        and what the own calls get (RF-55)."""

        return self._words or same

    @words.setter
    def words(self, words: Words | None) -> None:
        self._words = None if words is same else words
        self.router.words = self._words

    def own(self, name: str, read_only: bool = True, destructive: bool | None = None):
        """Register the decorated function as the tool ``name`` (RF-42), its text as its description,
        with the annotations of RF-34."""

        def decorate(function):
            self.server.add_tool(function, name=name, description=inspect.cleandoc(function.__doc__ or name),
                                 annotations=_annotations(read_only, destructive), structured_output=False)
            self.registered.append(name)
            return function

        return decorate

    # -------------------------------------------------------- errors and answers

    def error(self, error: BaseException) -> ToolError:
        """RF-44: ``[code] message; field: …; value: …``; anything else as the internal error, logged."""

        messages = self.program.messages
        if not isinstance(error, ProjectError):
            self.log.error("tool failed", exc_info=(type(error), error, error.__traceback__))
            error = self.program.error(messages.say("api.internal", operation="tool", kind=type(error).__name__,
                                                    detail=str(error)))
        info = error_info(error, self.words)
        extra = "".join(f"; {k}: {info[k]}" for k in ("field", "value") if info[k] is not None)
        return ToolError(f"[{info['code']}] {info['message']}{extra}")

    def answer(self, result: Any) -> Any:
        return json_safe(translate(result, self.program.messages, self.words))

    # -------------------------------------------------------- the arguments (RF-35 to RF-39)

    def _outside(self, value: str) -> ProjectError:
        return self.program.error(self.program.messages.say("mcp.outside_workdir", path=value,
                                                            workdir=str(self.workdir)))

    def _resolve(self, value: Any, written: bool) -> Any:
        if isinstance(value, (list, tuple)):
            return [self._resolve(v, written) for v in value]
        if not isinstance(value, (str, Path)) or not str(value):
            return value
        path = Path(value)
        resolved = (path if path.is_absolute() else self.workdir / path).resolve()
        if written and not resolved.is_relative_to(self.workdir):
            raise self._outside(str(value))
        return str(resolved)

    def arguments(self, name: str, given: dict) -> dict:
        """The arguments of a call: those given (not null), the open-ended keys as arguments, the
        paths taken from the working folder (those written refused outside it), the project when it
        is needed and only one is open, and the file of origin checked when the operation writes it."""

        catalog = self.program.catalog
        arguments = {k: v for k, v in given.items() if v is not None}
        if name in catalog.open_ended:
            arguments.update(arguments.pop(catalog.open_ended[name][0], None) or {})
        for parameter in catalog.read_paths.get(name, ()):
            if parameter in arguments:
                arguments[parameter] = self._resolve(arguments[parameter], written=False)
        written = catalog.write_paths.get(name, ())
        for parameter in written:
            if parameter in arguments:
                arguments[parameter] = self._resolve(arguments[parameter], written=True)
        parameters = inspect.signature(self.program.operations[name]).parameters
        if "project_id" in parameters and "project_id" not in arguments \
                and parameters["project_id"].default is inspect.Parameter.empty:
            projects = self.router.call("project_list")["projects"]
            if len(projects) != 1:
                raise self.program.error(self.program.messages.say("api.project_needed", count=len(projects)))
            arguments["project_id"] = projects[0]["project_id"]
        if name in catalog.writes_origin and not any(p in arguments for p in written):
            # RF-38 (R11): saving to the file the project came from is writing a file too
            found = next((p for p in self.router.call("project_list")["projects"]
                          if p["project_id"] == arguments.get("project_id")), None)
            if found is not None and found.get("path"):
                self._resolve(found["path"], written=True)
        return arguments

    # -------------------------------------------------------- a call

    def run(self, name: str, given: dict) -> Any:
        try:
            arguments = self.arguments(name, given)
            if name in self.program.catalog.long:
                return self.job(name, arguments)
            return self.answer(self.router.call(name, **arguments))
        except ToolError:
            raise
        except Exception as error:  # noqa: BLE001  (RF-44: every failure said)
            raise self.error(error) from None

    def job(self, name: str, arguments: dict) -> Any:
        """RF-40: a long operation as a job; its result when it ends within the short wait. To the
        window: through the channel, and cancelling it cancels it there; to the own workspace: with
        its cancel and progress when the operation takes them."""

        window = self.router.target()
        if window is not None:
            def function(cancelled, progress):
                try:
                    return window.call(name, **arguments)
                except ProjectError as error:
                    if error.said.code == "compute.cancelled":  # the window's Cancel, or job_cancel
                        raise _WindowCancelled() from None
                    raise

            def on_cancel():
                window.cancel(arguments.get("project_id"))
        else:
            parameters = inspect.signature(self.program.operations[name]).parameters

            def function(cancelled, progress):
                extra = {}
                if "cancelled" in parameters:
                    extra["cancelled"] = cancelled
                if "progress" in parameters:
                    extra["progress"] = progress
                return self.router.call_local(name, **arguments, **extra)

            on_cancel = None
        job = self.jobs.start(name, function, on_cancel)
        if self.jobs.wait(job):
            return self.job_answer(job)
        return self.answer(job.as_dict(self.words))

    def job_answer(self, job) -> Any:
        if job.state == DONE:
            return self.answer(job.result)
        if job.state == CANCELLED:
            return self.answer(job.as_dict(self.words))
        raise self.error(job.error)


# ------------------------------------------------------------ the server


def build_server(program: Program, description: ServerDescription, router: Router | None = None,
                 workdir: str | Path | None = None, window: bool = True, words: Words | None = None,
                 info: Callable[[], dict] | None = None, wait_seconds: float = WAIT_SECONDS,
                 keep_finished: int = KEEP_FINISHED, max_bytes: int = MAX_BYTES) -> MCPServer:
    """An ``MCPServer`` with a tool per operation of ``program`` and those of the server (RF-41),
    over ``router`` (by default: the window when it is open and ``window`` is true, else a workspace
    of its own). ``info`` adds the program's fields to ``server_info`` (RF-42); ``words`` is the
    translator (RF-45). The program is checked first (RF-54). ``server.state`` is the
    :class:`ServerState`, with ``own`` for the program's tools."""

    check_program(program)
    router = router or Router(program, description.workspace(), window=window, max_bytes=max_bytes)
    server = MCPServer(program.name, title=program.title, description=description.text,
                       instructions=description.instructions, version=program.version,
                       website_url=description.source_url)
    jobs = Jobs(program.messages, cancelled=(*program.cancelled, _WindowCancelled), error=program.error,
                wait_seconds=wait_seconds, keep_finished=keep_finished)
    state = ServerState(program, description, server, router, workdir, words, jobs)
    destructive = program.catalog.destructive

    for name in program.operations:
        parameters = tool_parameters(program, name)

        def make(_name=name, _parameters=parameters):
            def function(**given):
                return state.run(_name, given)

            function.__name__ = _name
            function.__signature__ = inspect.Signature(_parameters, return_annotation=Any)
            function.__annotations__ = {p.name: p.annotation for p in _parameters} | {"return": Any}
            return function

        read_only = program.catalog.kinds.get(name) == "read"
        server.add_tool(make(), name=name, description=tool_description(program, description, name),
                        annotations=_annotations(read_only, None if read_only else name in destructive),
                        structured_output=False)
        state.registered.append(name)

    @state.own("server_info")
    def server_info() -> Any:
        """What this server is, where the next calls go (the window of the program, with its process
        and version, or the server's own projects), its working folder (relative paths are taken from
        it, and files are written only inside it), the units and the open projects. Call it first."""

        try:
            status = state.router.status()
            projects = state.router.call("project_list")["projects"]
            extra = dict(info()) if info is not None else {}
        except Exception as error:  # noqa: BLE001
            raise state.error(error) from None
        return json_safe({"server": program.name, "version": program.version, "calls_go_to": status["target"],
                          "window": status["window"], "workdir": str(state.workdir), **extra,
                          "units": description.units, "open_projects": projects, "tools": len(state.registered),
                          "guide": f"resource {program.name}://guide", "source_code": description.source_url,
                          "licence": "AGPL-3.0-or-later"})

    @state.own("job_get")
    def job_get(job_id: Annotated[str, Field(description="The job, as a long call gave it («j1»).")]) -> Any:
        """The state of a job (running, done, failed, cancelled), its progress (done of total; null when
        the window computes it) and, when it ended, its result or its error."""

        try:
            job = state.jobs.get(job_id)
        except ProjectError as error:
            raise state.error(error) from None
        if job.state == FAILED:
            raise state.error(job.error)
        return state.answer(job.as_dict(state.words))

    @state.own("job_cancel", read_only=False)
    def job_cancel(job_id: Annotated[str, Field(description="The job to stop («j1»).")]) -> Any:
        """Stop a job (its calculation stops; the results it had stay as they were). A job that ended
        stays as it ended."""

        try:
            job = state.jobs.cancel(job_id)
        except ProjectError as error:
            raise state.error(error) from None
        state.jobs.wait(job, CANCEL_WAIT_SECONDS)
        return state.answer({k: v for k, v in job.as_dict(state.words).items() if k != "result"})

    @state.own("job_list")
    def job_list() -> Any:
        """Every job of this server with its state and progress."""

        return state.answer({"jobs": [{k: v for k, v in j.as_dict(state.words).items() if k not in ("result", "error")}
                                      for j in state.jobs.listing()]})

    @server.resource(f"{program.name}://guide", name="guide", mime_type="text/markdown",
                     description=f"How to use {program.title} from an agent.")
    def guide() -> str:
        return description.guide

    server.state = state
    return server
