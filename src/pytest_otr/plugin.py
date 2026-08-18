from __future__ import annotations

import os
import pathlib
import platform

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


@pytest.hookimpl(trylast=True)
def pytest_configure(config):
    path = config.getoption("otr_report")
    if path and not getattr(config, "workerinput", None):
        config._otr = OtrReporter(path)
        config.pluginmanager.register(config._otr)


@pytest.hookimpl(tryfirst=True)
def pytest_unconfigure(config):
    reporter = getattr(config, "_otr", None)
    if reporter is not None:
        config.pluginmanager.unregister(reporter)
        del config._otr


class OtrReporter:
    def __init__(self, path: str):
        report_path = pathlib.Path(path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        self._writer = EventWriter(report_path)
        self._counter = 0
        self._modules: dict[str, str] = {}
        self._tests: dict[str, dict] = {}

    def _next_id(self) -> str:
        self._counter += 1
        return str(self._counter)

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
        module_id = self._module_container_id(nodeid)
        if report.when == "setup":
            self._tests[nodeid] = {
                "id": self._next_id(),
                "status": None,
                "reason": None,
                "outputs": [],
                "name": nodeid.split("::")[-1],
            }
            self._writer.started(
                self._tests[nodeid]["id"], now(), self._tests[nodeid]["name"], parent_id=module_id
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

    def _module_container_id(self, nodeid: str) -> str:
        module = nodeid.split("::")[0]
        if module not in self._modules:
            module_id = self._next_id()
            self._modules[module] = module_id
            self._writer.started(module_id, now(), module, parent_id=ROOT_ID)
        return self._modules[module]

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
            if getattr(report, "wasxfail", None):
                test["status"] = "FAILED"
                test["reason"] = f"XPASS: {report.wasxfail}"
            elif test["status"] is None:
                test["status"] = "SUCCESSFUL"
            return
        if outcome == "skipped":
            wasxfail = getattr(report, "wasxfail", None)
            reason = str(report.longrepr) if report.longrepr else None
            if wasxfail:
                test["status"] = "SKIPPED"
                test["reason"] = f"xfail: {wasxfail}"
            elif test["status"] is None:
                test["status"] = "SKIPPED"
                test["reason"] = reason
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
        for module, module_id in self._modules.items():
            self._writer.finished(module_id, now(), status="SUCCESSFUL")
        self._writer.finished(ROOT_ID, now(), status="SUCCESSFUL")
        self._writer.close()


def _get_user() -> str:
    for name in ("USER", "USERNAME", "LOGNAME"):
        value = os.environ.get(name)
        if value:
            return value
    return "unknown"