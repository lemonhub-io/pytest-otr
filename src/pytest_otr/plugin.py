from __future__ import annotations

import pytest


@pytest.hookimpl(trylast=True)
def pytest_addoption(parser):
    parser.addoption(
        "--otr-report",
        dest="otr_report",
        default=None,
        metavar="PATH",
        help="Write an Open Test Reporting (OTR) events XML file to PATH",
    )