# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: the channel between the window and the MCP server (RF-22 to RF-31, RF-55).

With a real channel (a named pipe on Windows, a Unix socket elsewhere) and the discovery file in a
folder of the test's own, put back afterwards (rule 5)."""

from __future__ import annotations

import json
import math
import os
import stat
import sys
import threading
from multiprocessing.connection import AuthenticationError, Client
from pathlib import Path

from _automation import MESSAGES, ApiError, Workspace, make_program, settings, spanish, window

from ogr_coreblock.automation.bridge import (
    FAMILIES,
    MAX_BYTES,
    PROTOCOL,
    BridgeClient,
    BridgeServer,
    Router,
    decode,
    discovery_path,
    encode,
    error_from_wire,
    error_to_wire,
    find_window,
    read_discovery,
    settings_folder,
)
from ogr_coreblock.automation.messages import FieldError, Messages, ProjectError, Term

PROGRAM = make_program()


# ------------------------------------------------------------ T9, RF-28: the form of the messages


def test_results_travel_with_their_bytes_paths_and_non_finite_numbers():
    sent = {"png": b"\x89PNG\x00", "path": Path("a") / "b.json", "fs": [math.inf, -math.inf, math.nan, 1.5],
            "pair": (1, 2)}
    back = decode(encode(sent))
    assert back["png"] == b"\x89PNG\x00" and back["path"] == str(Path("a") / "b.json")
    assert back["fs"][:2] == [math.inf, -math.inf] and math.isnan(back["fs"][2]) and back["fs"][3] == 1.5
    assert back["pair"] == [1, 2]


def test_an_error_of_a_field_comes_back_as_the_same_error_with_its_path():
    error = FieldError(MESSAGES.say("slope.dip", path="slope.dip", found=95), "slope.dip")
    again = error_from_wire(json.loads(json.dumps(error_to_wire(error, PROGRAM))), PROGRAM)
    assert type(again) is FieldError and again.path == "slope.dip"
    assert again.said.code == "slope.dip" and again.said.render(spanish) == error.said.render(spanish)
    plain = error_from_wire(error_to_wire(ApiError(MESSAGES.say("api.nothing_to_undo")), PROGRAM), PROGRAM)
    assert type(plain) is ApiError and plain.said.code == "api.nothing_to_undo"


def test_terms_and_nested_messages_travel():
    said = MESSAGES.say("export.written", path=Term("The calculation was cancelled"))
    again = error_from_wire(error_to_wire(ApiError(said), PROGRAM), PROGRAM)
    assert again.said.render(spanish) == "Escrito en Se canceló el cálculo"


def test_any_other_exception_travels_as_the_internal_error_of_the_bridge():
    data = error_to_wire(RuntimeError("the window broke"), PROGRAM)
    again = error_from_wire(data, PROGRAM)
    assert again.said.code == "api.internal"
    assert again.said.fields == {"operation": "bridge", "kind": "RuntimeError", "detail": "the window broke"}


def test_an_error_with_a_code_this_side_does_not_know_becomes_the_internal_error():
    # R1: a window and a server of different versions; the two copies of the programs raised KeyError
    later = Messages({**MESSAGES.templates, "later.code": "A later message about {x}"})
    data = error_to_wire(ApiError(later.say("later.code", x=1)), PROGRAM)
    again = error_from_wire(data, PROGRAM)
    assert type(again) is ApiError and again.said.code == "api.internal"
    assert again.said.fields == {"operation": "bridge", "kind": "later.code", "detail": "A later message about 1"}
    assert again.said.english == "bridge failed unexpectedly (later.code): A later message about 1"
    # a known code whose fields this side's template does not find, and an unknown nested one
    fields = {"said": {"code": "slope.dip", "message": "a dip of another version", "fields": {"dip": "95"}},
              "path": "slope.dip"}
    odd = error_from_wire(fields, PROGRAM)
    assert odd.said.code == "api.internal" and odd.said.fields["detail"] == "a dip of another version"
    assert type(odd) is FieldError and odd.path == "slope.dip"
    nested = {"said": {"code": "export.written", "message": "Written to a later thing", "fields": {"path": "x"},
                       "said": {"path": {"code": "later.code", "message": "a later thing", "fields": {}}}},
              "path": None}
    assert error_from_wire(nested, PROGRAM).said.fields["kind"] == "export.written"


def test_the_messages_of_today_of_the_two_programs_read_the_same():
    # protocol 1: the requests and answers the two copies write today
    assert PROTOCOL == 1
    assert decode(b'{"op": "slope_get", "kwargs": {"project_id": "p1"}}') == {
        "op": "slope_get", "kwargs": {"project_id": "p1"}}
    assert decode(b'{"ok": true, "result": {"png": {"__bytes__": "AAE="}}}') == {"ok": True, "result": {
        "png": b"\x00\x01"}}
    today = {"said": {"code": "slope.dip", "message": "slope.dip: the dip must be from 0 to 90°, not 95",
                      "fields": {"path": "slope.dip", "found": "95"}}, "path": "slope.dip"}
    assert error_from_wire(today, PROGRAM).said.english == "slope.dip: the dip must be from 0 to 90°, not 95"


# ------------------------------------------------------------ T10, RF-22 to RF-27: the channel


def test_the_channel_is_a_pipe_or_a_unix_socket_named_after_the_program():
    with settings() as folder, window() as server:
        assert server.family in FAMILIES == ("AF_PIPE", "AF_UNIX")
        assert server.family == ("AF_PIPE" if sys.platform == "win32" else "AF_UNIX")
        assert "ogr-toyblock-" in server.address and f"-{os.getpid()}-" in server.address
        assert server.address.endswith("" if sys.platform == "win32" else ".sock")
        with window() as second:  # each channel its own address, also in one process
            assert second.address != server.address
        assert discovery_path(PROGRAM) == folder / "ogr-toyblock-bridge.json"
        assert settings_folder(PROGRAM) == folder


def test_the_settings_folder_without_the_variable_is_that_of_the_user():
    before = os.environ.pop("OGR_SETTINGS_DIR", None)
    try:
        folder = settings_folder(PROGRAM)
    finally:
        if before is not None:
            os.environ["OGR_SETTINGS_DIR"] = before
    expected = "OGR ToyBlock" if sys.platform in ("win32", "darwin") else "ogr-toyblock"
    assert folder.name == expected, folder


def test_the_discovery_file_has_its_seven_fields_and_is_the_users_alone():
    with settings(), window() as server:
        info = json.loads(discovery_path(PROGRAM).read_text(encoding="utf-8"))
        assert set(info) == {"protocol", "address", "family", "authkey", "pid", "version", "title"}
        assert info["protocol"] == 1 and info["address"] == server.address and info["family"] == server.family
        assert len(bytes.fromhex(info["authkey"])) == 32 and info["pid"] == os.getpid()
        assert info["version"] == "0.0.1" and info["title"] == "OGR ToyBlock"
        if sys.platform != "win32":
            assert stat.S_IMODE(discovery_path(PROGRAM).stat().st_mode) == 0o600
    with settings(), window() as again:
        assert again.authkey != server.authkey  # a new key each time a window opens its channel


def test_who_does_not_know_the_key_is_refused_and_the_channel_goes_on():
    with settings(), window() as server:
        try:
            Client(server.address, family=server.family, authkey=b"\x00" * 32)
        except (AuthenticationError, OSError, EOFError):
            pass
        else:
            raise AssertionError("a wrong key was accepted")
        assert find_window(PROGRAM).call("slope_get", project_id="p1") == {
            "echo": {"op": "slope_get", "kwargs": {"project_id": "p1"}}}


def test_closing_removes_the_discovery_file_only_when_it_is_its_own():
    with settings():
        with window():
            assert discovery_path(PROGRAM).is_file()
        assert not discovery_path(PROGRAM).exists()
        with window() as first:
            other = dict(json.loads(discovery_path(PROGRAM).read_text(encoding="utf-8")), pid=os.getpid() + 1)
            discovery_path(PROGRAM).write_text(json.dumps(other), encoding="utf-8")
            first.close()
            assert discovery_path(PROGRAM).is_file()  # the second window's file stays


def test_a_file_that_is_unreadable_of_another_protocol_of_a_network_family_or_mute_gives_no_window():
    with settings():
        assert read_discovery(PROGRAM) is None and find_window(PROGRAM) is None
        discovery_path(PROGRAM).parent.mkdir(parents=True, exist_ok=True)
        discovery_path(PROGRAM).write_text("{not json", encoding="utf-8")
        assert find_window(PROGRAM) is None
        with window():
            good = json.loads(discovery_path(PROGRAM).read_text(encoding="utf-8"))
            for bad in ({**good, "protocol": 2}, {**good, "family": "AF_INET", "address": ["127.0.0.1", 9]}):
                discovery_path(PROGRAM).write_text(json.dumps(bad), encoding="utf-8")
                assert read_discovery(PROGRAM) is None and find_window(PROGRAM) is None
            discovery_path(PROGRAM).write_text(json.dumps(good), encoding="utf-8")
            assert find_window(PROGRAM) is not None
        discovery_path(PROGRAM).write_text(json.dumps(good), encoding="utf-8")  # the window is gone
        assert read_discovery(PROGRAM) is not None and find_window(PROGRAM) is None


def test_the_three_requests_hello_an_operation_and_cancel():
    seen = []

    def handler(request):
        seen.append(request)
        return {"cancelled": request["cancel"]} if "cancel" in request else {"dip": 60.0}

    with settings(), window(handler):
        client = find_window(PROGRAM)
        assert client.hello() == {"protocol": 1, "pid": os.getpid(), "version": "0.0.1", "title": "OGR ToyBlock"}
        assert client.call("slope_get", project_id="p1") == {"dip": 60.0}
        client.cancel("p1")
        client.cancel()
    assert seen == [{"op": "slope_get", "kwargs": {"project_id": "p1"}}, {"cancel": "p1"}, {"cancel": None}]


def test_an_error_of_the_window_comes_back_as_the_same_error():
    def handler(request):
        raise FieldError(MESSAGES.say("slope.dip", path="slope.dip", found=95), "slope.dip")

    with settings(), window(handler):
        try:
            find_window(PROGRAM).call("slope_set", project_id="p1", dip=95)
        except FieldError as error:
            assert error.path == "slope.dip" and error.said.fields["found"] == "95"
        else:
            raise AssertionError("no error")


# ------------------------------------------------------------ T11, RF-29, RF-31: size and failures


def test_the_largest_message_is_a_parameter_that_refuses_a_larger_one():
    assert MAX_BYTES == 256 * 1024 * 1024
    big = {"blob": "x" * 2048}
    with settings(), window(lambda request: big):
        assert find_window(PROGRAM).call("slope_get") == big  # with the default, it passes
    with settings(), window(lambda request: big, max_bytes=1024) as server:
        client = BridgeClient(read_discovery(PROGRAM), PROGRAM, max_bytes=1024)
        try:
            client.call("slope_get")
        except OSError:
            pass
        else:
            raise AssertionError("a result of 2 KiB passed a limit of 1 KiB")
        # a request larger than the window takes is refused with an error, and the channel goes on
        try:
            BridgeClient(read_discovery(PROGRAM), PROGRAM).call("slope_set", note="y" * 4096)
        except ProjectError as error:
            assert error.said.code == "api.internal" and error.said.fields["operation"] == "bridge"
            assert error.said.fields["kind"] == "OSError"
        else:
            raise AssertionError("a request of 4 KiB passed a limit of 1 KiB")
        server.handler = lambda request: {"small": True}
        assert client.call("slope_get") == {"small": True}


def test_a_handler_that_raises_anything_answers_an_error_and_the_channel_goes_on():
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            raise RuntimeError("broken")
        return {"ok": len(calls)}

    with settings(), window(handler):
        client = find_window(PROGRAM)
        try:
            client.call("slope_get")
        except ApiError as error:
            assert error.said.fields == {"operation": "bridge", "kind": "RuntimeError", "detail": "broken"}
        else:
            raise AssertionError("no error")
        assert client.call("slope_get") == {"ok": 2}


# ------------------------------------------------------------ T12, RF-30, RF-55: where a call goes


def test_a_call_goes_to_the_window_when_it_answers_and_to_the_own_workspace_otherwise():
    workspace = Workspace()
    with settings():
        router = Router(PROGRAM, workspace)
        assert router.status() == {"target": "server", "window": None}
        assert router.call("project_new")["project_id"] == "p1"
        with window(lambda request: {"from": "window"}):
            assert router.status()["target"] == "window"
            assert router.status()["window"]["title"] == "OGR ToyBlock"
            assert router.call("project_list") == {"from": "window"}
            # without the window, as the server started with --no-window (rule 7: it moves the target)
            alone = Router(PROGRAM, workspace, window=False)
            assert alone.status() == {"target": "server", "window": None}
            assert alone.call("project_list") == {"projects": [{"project_id": "p1", "path": None}]}


def test_the_calls_on_the_own_workspace_go_one_at_a_time():
    inside, most = [0], [0]
    lock = threading.Lock()

    def local(name, **kwargs):
        with lock:
            inside[0] += 1
            most[0] = max(most[0], inside[0])
        threading.Event().wait(0.02)
        with lock:
            inside[0] -= 1
        return name

    router = Router(PROGRAM, Workspace(), window=False, local=local)
    threads = [threading.Thread(target=router.call, args=("slope_get",)) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)
    assert most[0] == 1


def test_the_translator_goes_to_the_own_calls_and_never_to_the_window():
    # RF-55, anomaly A2: a translator in a request becomes a text on the channel
    workspace = Workspace()
    seen = []
    with settings():
        router = Router(PROGRAM, workspace, words=spanish)
        project_id = router.call("project_new")["project_id"]
        router.call("compute", project_id=project_id)
        assert workspace.calls == ["compute translate=True"]
        Router(PROGRAM, workspace).call("compute", project_id=project_id)
        assert workspace.calls[-1] == "compute translate=False"  # rule 7: without words, none
        with window(lambda request: seen.append(request) or {}):
            router.call("compute", project_id=project_id)
    assert seen == [{"op": "compute", "kwargs": {"project_id": project_id}}]
