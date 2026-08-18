import xml.etree.ElementTree as ET

import pytest

EVENTS_NS = "https://schemas.opentest4j.org/reporting/events/0.2.0"


def test_xdist_parallel_runs_report_all_tests(pytester):
    pytest.importorskip("xdist")
    source = "\n\n".join(
        f"def test_{i}():\n    assert {i} % 3 != 0" for i in range(12)
    )
    pytester.makepyfile(test_many=source)
    result = pytester.runpytest("-n", "2", "--otr-report", "events.xml")
    assert result.ret != 0
    root = ET.parse(str(pytester.path / "events.xml")).getroot()
    started = [e for e in root if e.tag == f"{{{EVENTS_NS}}}started"]
    test_names = {
        e.attrib["name"]
        for e in started
        if not e.attrib["name"].endswith(".py") and e.attrib["name"] != "pytest session"
    }
    assert len(test_names) == 12  # 全部测试都在
    module_starts = [e for e in started if e.attrib["name"].endswith(".py")]
    assert len(module_starts) == 1  # 模块容器只创建一次