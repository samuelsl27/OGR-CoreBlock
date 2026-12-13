# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: long calculations as jobs with a state, a progress and a cancel (RF-16 to RF-21,
RF-56)."""

from __future__ import annotations

import threading
import time

from _automation import MESSAGES, ApiError, Cancelled, spanish

from ogr_coreblock.automation.jobs import CANCELLED, DONE, FAILED, RUNNING, Jobs
from ogr_coreblock.automation.messages import ProjectError


def _jobs(**kwargs) -> Jobs:
    return Jobs(MESSAGES, cancelled=(Cancelled,), error=ApiError, **kwargs)


def _quick(value):
    return lambda cancelled, progress: value


def _until_stopped(cancelled, progress):
    while not cancelled():
        time.sleep(0.005)
    raise Cancelled()


# ------------------------------------------------------------ RF-16, RF-17: a job and its state


def test_jobs_are_numbered_and_their_function_gets_a_cancel_question_and_a_progress():
    jobs = _jobs()
    seen = {}
    gate = threading.Event()

    def work(cancelled, progress):
        progress(2, 5)
        seen["cancelled"] = cancelled()
        gate.wait(5)
        return {"fs": 1.2}

    first = jobs.start("compute", work)
    second = jobs.start("compute", _quick(1))
    assert (first.id, second.id) == ("j1", "j2")
    time.sleep(0.05)
    running = first.as_dict()
    assert running["state"] == RUNNING and running["progress"] == {"done": 2, "total": 5}
    assert running["job_id"] == "j1" and running["operation"] == "compute" and "result" not in running
    gate.set()
    assert jobs.wait(first, 5)
    done = first.as_dict()
    assert done["state"] == DONE and done["result"] == {"fs": 1.2} and seen["cancelled"] is False
    assert isinstance(done["seconds"], float) and done["seconds"] > 0
    assert jobs.wait(second, 5) and second.as_dict()["progress"] is None


def test_a_job_that_fails_gives_its_error_as_field_value_and_reason():
    jobs = _jobs()

    def refused(cancelled, progress):
        raise ApiError(MESSAGES.say("slope.dip", path="slope.dip", found=95))

    job = jobs.start("slope_set", refused)
    jobs.wait(job, 5)
    out = job.as_dict()
    assert out["state"] == FAILED and out["error"]["code"] == "slope.dip" and out["error"]["value"] == "95"
    assert job.as_dict(spanish)["error"]["reason"] == "el buzamiento va de 0 a 90°, no 95"


def test_anything_else_a_job_raises_is_the_internal_error_with_its_operation():
    jobs = _jobs()
    job = jobs.start("compute", lambda cancelled, progress: 1 / 0)
    jobs.wait(job, 5)
    assert job.state == FAILED and type(job.error) is ApiError
    assert job.error.said.fields == {"operation": "compute", "kind": "ZeroDivisionError",
                                     "detail": "division by zero"}


# ------------------------------------------------------------ RF-18, RF-20: cancelling


def test_cancelling_a_running_job_stops_it_and_calls_what_it_declared():
    jobs = _jobs()
    called = []
    job = jobs.start("compute", _until_stopped, on_cancel=lambda: called.append("window"))
    assert jobs.cancel(job.id) is job
    assert jobs.wait(job, 5)
    assert job.state == CANCELLED and called == ["window"]


def test_a_job_that_ended_stays_as_it_ended_when_cancelled():
    jobs = _jobs()
    called = []
    job = jobs.start("compute", _quick(7), on_cancel=lambda: called.append("window"))
    jobs.wait(job, 5)
    jobs.cancel(job.id)
    assert job.state == DONE and job.result == 7 and called == []


def test_a_run_that_stopped_and_said_so_is_cancelled_with_its_result():
    jobs = _jobs()

    def batch(cancelled, progress):
        while not cancelled():
            time.sleep(0.005)
        return {"cancelled": True, "done": 3}

    job = jobs.start("batch_run", batch)
    jobs.cancel(job.id)
    jobs.wait(job, 5)
    assert job.state == CANCELLED and job.as_dict()["result"] == {"cancelled": True, "done": 3}
    # the same result without a cancel asked is a done job
    plain = jobs.start("batch_run", _quick({"cancelled": True}))
    jobs.wait(plain, 5)
    assert plain.state == DONE


def test_without_the_cancellation_declared_by_the_program_it_is_a_failure():
    jobs = Jobs(MESSAGES)
    job = jobs.start("compute", _until_stopped)
    jobs.cancel(job.id)
    jobs.wait(job, 5)
    assert job.state == FAILED and job.error.said.code == "api.internal"
    assert type(job.error) is ProjectError


# ------------------------------------------------------------ RF-19: the short wait


def test_the_short_wait_moves_whether_a_call_gets_the_result_or_the_job():
    def slow(cancelled, progress):
        time.sleep(0.3)
        return 1

    assert _jobs().wait_seconds == 2.0
    short = _jobs(wait_seconds=0.05)
    assert short.wait(short.start("compute", slow)) is False
    long = _jobs(wait_seconds=2.0)
    assert long.wait(long.start("compute", slow)) is True


# ------------------------------------------------------------ RF-21: an unknown job


def test_an_unknown_job_is_said_with_its_id():
    try:
        _jobs().get("j9")
    except ApiError as error:
        assert error.said.code == "job.unknown" and error.said.fields == {"job_id": "j9"}
    else:
        raise AssertionError("no error")


# ------------------------------------------------------------ RF-56: the finished jobs kept


def test_fifty_finished_jobs_are_kept_and_the_oldest_is_forgotten_first():
    jobs = _jobs()
    assert jobs.keep_finished == 50
    for _ in range(51):
        jobs.wait(jobs.start("compute", _quick(1)), 5)
    ids = [job.id for job in jobs.listing()]
    assert ids == [f"j{n}" for n in range(2, 52)], ids
    try:
        jobs.get("j1")
    except ApiError as error:
        assert error.said.code == "job.unknown"
    else:
        raise AssertionError("j1 is still there")


def test_the_count_kept_is_a_parameter_and_a_running_job_is_never_forgotten():
    jobs = _jobs(keep_finished=3)
    running = jobs.start("compute", _until_stopped)
    for _ in range(4):
        jobs.wait(jobs.start("compute", _quick(1)), 5)
    assert [job.id for job in jobs.listing()] == ["j1", "j3", "j4", "j5"]
    assert jobs.get("j1") is running
    jobs.cancel("j1")
    jobs.wait(running, 5)
    # now it is a finished one too, the latest: the oldest finished goes
    assert [job.id for job in jobs.listing()] == ["j1", "j4", "j5"]
