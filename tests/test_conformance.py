import subprocess
import sys
from pathlib import Path

import lxml.etree as ET

SCHEMAS = Path(__file__).parent / "schemas"


def _validate(xml_path: Path):
    events_schema = ET.XMLSchema(ET.parse(str(SCHEMAS / "events-0.2.0.xsd")))
    doc = ET.parse(str(xml_path))
    return events_schema.validate(doc), events_schema.error_log


def test_generated_report_conforms_to_otr_schema(pytester):
    pytester.makepyfile(
        test_all="""
        import pytest

        def test_passed():
            assert True

        def test_failed():
            assert False

        @pytest.mark.skip(reason="x")
        def test_skipped():
            pass

        @pytest.mark.xfail
        def test_xfail():
            assert False

        def test_prints():
            print("hi")
            assert True
        """
    )
    pytester.runpytest("--otr-report", "events.xml", "--capture=sys")
    valid, log = _validate(pytester.path / "events.xml")
    assert valid, str(log)


def test_cli_convert_and_html_report(tmp_path, pytester):
    java = subprocess.run(["java", "-version"], capture_output=True)
    if java.returncode != 0:
        pytest_skip = __import__("pytest").skip
        pytest_skip("Java not available")
    pytester.makepyfile(
        """
        def test_hello():
            assert True
        """
    )
    pytester.runpytest("--otr-report", "events.xml")
    jar = tmp_path / "otr-cli.jar"
    subprocess.run(
        [
            "curl", "-sL", "-o", str(jar),
            "https://repo1.maven.org/maven2/org/opentest4j/reporting/open-test-reporting-cli/0.2.7/open-test-reporting-cli-0.2.7-standalone.jar",
        ],
        check=True,
    )
    proc = subprocess.run(
        ["java", "-jar", str(jar), "validate", "events.xml"],
        capture_output=True,
        text=True,
        cwd=str(pytester.path),
    )
    assert proc.returncode == 0, proc.stderr
    proc = subprocess.run(
        ["java", "-jar", str(jar), "html-report", "--output", "report.html", "events.xml"],
        capture_output=True,
        text=True,
        cwd=str(pytester.path),
    )
    assert proc.returncode == 0, proc.stderr
    assert (pytester.path / "report.html").exists()