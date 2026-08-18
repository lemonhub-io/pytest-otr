import xml.etree.ElementTree as ET

CORE_NS = "https://schemas.opentest4j.org/reporting/core/0.2.0"
EVENTS_NS = "https://schemas.opentest4j.org/reporting/events/0.2.0"


def test_captures_stdout_and_stderr(pytester):
    pytester.makepyfile(
        test_cap="""
        import sys

        def test_prints():
            print("hello stdout")
            print("hello stderr", file=sys.stderr)
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    root = ET.parse(str(pytester.path / "events.xml")).getroot()
    outputs = root.findall(
        f"{{{EVENTS_NS}}}finished/{{{CORE_NS}}}attachments/{{{CORE_NS}}}output"
    )
    sources = {o.attrib["source"]: o.text for o in outputs}
    assert sources.get("stdout") == "hello stdout\n"
    assert sources.get("stderr") == "hello stderr\n"