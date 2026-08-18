from __future__ import annotations

import os
import pathlib
import platform
import socket
import warnings
from typing import IO

import pytest

from pytest_otr.writer import EventWriter, now

ROOT_ID = "0"


@pytest.hookimpl(trylast=True)
def pytest_addoption(parser):
    parser.addoption(
        "--otr-report",
        dest="otr_report",
        default=None,
        metavar="PATH",
        help="Write an Open Test Reporting (OTR) events XML file to PATH",
    )
    parser.addoption(
        "--otr-socket",
        dest="otr_socket",
        default=None,
        type=int,
        metavar="PORT",
        help="Stream OTR events to 127.0.0.1:PORT (mutually exclusive with --otr-report)",
    )


@pytest.hookimpl(trylast=True)
def pytest_configure(config):
    path = config.getoption("otr_report")
    port = config.getoption("otr_socket")
    if port and path:
        raise pytest.UsageError("specify either --otr-report or --otr-socket")
    if config.getoption("workerinput", None) is not None:
        return
    if path:
        config._otr = OtrReporter(pathlib.Path(path))
        config.pluginmanager.register(config._otr)
    elif port:
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        except OSError as exc:
            warnings.warn(f"--otr-socket: cannot connect to 127.0.0.1:{port}: {exc}")
            return
        sock.settimeout(None)
        stream = sock.makefile("w", encoding="utf-8")
        config._otr = OtrReporter(stream)
        config.pluginmanager.register(config._otr)


@pytest.hookimpl(tryfirst=True)
def pytest_unconfigure(config):
    reporter = getattr(config, "_otr", None)
    if reporter is not None:
        config.pluginmanager.unregister(reporter)
        del config._otr


class OtrReporter:
    def __init__(self, target: pathlib.Path | IO[str]):
        if isinstance(target, pathlib.Path):
            target.parent.mkdir(parents=True, exist_ok=True)
        self._writer = EventWriter(target)
        self._counter = 0
        self._containers: dict[str, str] = {}
        self._container_order: list[str] = []
        self._tests: dict[str, dict] = {}

    def _next_id(self) -> str:
        self._counter += 1
        return str(self._counter)

    def _container_chain(self, nodeid: str) -> str:
        """Ensures containers for every prefix of nodeid exist, returns leaf container id."""
        parts = nodeid.split("::")
        current_parent = ROOT_ID
        leaf_id = ROOT_ID
        for i in range(1, len(parts)):
            key = "::".join(parts[:i])
            if key not in self._containers:
                container_id = self._next_id()
                self._containers[key] = container_id
                self._container_order.append(key)
                self._writer.started(
                    container_id, now(), parts[i - 1], parent_id=current_parent
                )
            leaf_id = self._containers[key]
            current_parent = leaf_id
        return leaf_id

    @pytest.hookimpl(tryfirst=True)
    def pytest_sessionstart(self, session):
        writer = self._writer
        writer.infrastructure(
            host_name=platform.node(),
            user_name=_get_user(),
            operating_system=platform.platform(),
            cpu_cores=os.cpu_count(),
        )
        writer.started(ROOT_ID, now(), "pytest session")

    def pytest_runtest_logreport(self, report):
        nodeid = report.nodeid
        container_id = self._container_chain(nodeid)
        if report.when == "setup":
            self._tests[nodeid] = {
                "id": self._next_id(),
                "status": None,
                "reason": None,
                "outputs": [],
                "name": nodeid.split("::")[-1],
            }
            self._writer.started(
                self._tests[nodeid]["id"], now(), self._tests[nodeid]["name"], parent_id=container_id
            )
        if nodeid in self._tests:
            self._update_status(nodeid, report)
            if report.when == "teardown":
                test = self._tests.pop(nodeid)
                self._writer.finished(
                    test["id"],
                    now(),
                    status=test["status"],
                    reason=test["reason"],
                    outputs=test["outputs"],
                )

    def _update_status(self, nodeid: str, report):
        test = self._tests[nodeid]
        if report.when == "call":
            for source in ("capstdout", "capstderr"):
                captured = getattr(report, source, None)
                if captured:
                    test["outputs"].append((source[3:], captured))
        outcome = report.outcome
        if outcome == "failed":
            status, reason = "FAILED", report.longreprtext
            if report.when != "call":
                status = "ERRORED"
            test["status"] = status
            test["reason"] = reason
            return
        if outcome == "passed":
            if hasattr(report, "wasxfail"):
                test["status"] = "FAILED"
                test["reason"] = f"XPASS: {report.wasxfail or ''}"
            elif test["status"] is None:
                test["status"] = "SUCCESSFUL"
            return
        if outcome == "skipped":
            if hasattr(report, "wasxfail"):
                test["status"] = "SKIPPED"
                test["reason"] = f"xfail: {report.wasxfail or ''}"
            elif test["status"] is None:
                test["status"] = "SKIPPED"
                test["reason"] = str(report.longrepr) if report.longrepr else None
            return

    def pytest_collectreport(self, report):
        if report.failed and not report.nodeid.startswith("::"):
            module = report.nodeid.split("::")[0] if "::" in report.nodeid else str(report.nodeid)
            if module:
                container_id = self._next_id()
                self._writer.started(container_id, now(), module, parent_id=ROOT_ID)
                self._writer.finished(
                    container_id, now(), status="ABORTED", reason=str(report.longrepr)
                )

    def pytest_sessionfinish(self, session, exitstatus):
        for key in reversed(self._container_order):
            self._writer.finished(self._containers[key], now(), status="SUCCESSFUL")
        self._writer.finished(ROOT_ID, now(), status="SUCCESSFUL")
        self._writer.close()


def _get_user() -> str:
    for name in ("USER", "USERNAME", "LOGNAME"):
        value = os.environ.get(name)
        if value:
            return value
    return "unknown"