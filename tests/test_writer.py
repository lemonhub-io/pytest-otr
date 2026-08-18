import xml.etree.ElementTree as ET

from pytest_otr.writer import EventWriter, now

EVENTS_NS = "https://schemas.opentest4j.org/reporting/events/0.2.0"
CORE_NS = "https://schemas.opentest4j.org/reporting/core/0.2.0"


def test_writes_valid_document_structure(tmp_path):
    path = tmp_path / "events.xml"
    with EventWriter(path) as writer:
        writer.infrastructure(host_name="host", user_name="alice")
        writer.started("1", now(), "container")
        writer.started("2", now(), "test", parent_id="1")
        writer.finished("2", now(), status="SUCCESSFUL")
        writer.finished("1", now())

    root = ET.parse(path).getroot()
    assert root.tag == f"{{{EVENTS_NS}}}events"
    started = [e for e in root if e.tag == f"{{{EVENTS_NS}}}started"]
    finished = [e for e in root if e.tag == f"{{{EVENTS_NS}}}finished"]
    assert len(started) == 2 and len(finished) == 2
    assert started[1].attrib["parentId"] == "1"
    result = finished[0].find(f"{{{CORE_NS}}}result")
    assert result is not None and result.attrib["status"] == "SUCCESSFUL"


def test_escapes_special_characters(tmp_path):
    path = tmp_path / "events.xml"
    with EventWriter(path) as writer:
        writer.started('1"', now(), 'test <"a&b">', parent_id="p&")
        writer.finished('1"', now(), status="FAILED", reason='boom <&>"')

    content = path.read_text()
    assert 'id="1&quot;"' in content
    assert 'name="test &lt;&quot;a&amp;b&quot;&gt;"' in content
    assert "<reason>boom &lt;&amp;&gt;&quot;</reason>" in content


def test_outputs_written_in_core_namespace(tmp_path):
    path = tmp_path / "events.xml"
    with EventWriter(path) as writer:
        writer.finished(
            "1", now(), status="SUCCESSFUL", outputs=[("stdout", "hello\n")]
        )

    root = ET.parse(path).getroot()
    output = root.find(
        f"{{{EVENTS_NS}}}finished/{{{CORE_NS}}}attachments/{{{CORE_NS}}}output"
    )
    assert output is not None
    assert output.attrib["source"] == "stdout"
    assert output.text == "hello\n"


def test_infrastructure_elements(tmp_path):
    path = tmp_path / "events.xml"
    with EventWriter(path) as writer:
        writer.infrastructure(host_name="h", user_name="u", cpu_cores=8)

    root = ET.parse(path).getroot()
    infra = root.find(f"{{{CORE_NS}}}infrastructure")
    assert infra is not None
    assert infra.find(f"{{{CORE_NS}}}hostName").text == "h"
    assert infra.find(f"{{{CORE_NS}}}userName").text == "u"
    assert infra.find(f"{{{CORE_NS}}}cpuCores").text == "8"