# pytest-otr

pytest plugin that streams test results in the [Open Test Reporting (OTR)](
https://github.com/ota4j-team/open-test-reporting) event-based XML format,
maintained by the JUnit team.

## Usage

```
pytest --otr-report events.xml
```

Writes an OTR `events-0.2.0.xsd`-conformant XML file. Validate with the
official CLI:

```
java -jar open-test-reporting-cli-0.2.7-standalone.jar validate events.xml
java -jar open-test-reporting-cli-0.2.7-standalone.jar html-report --output report.html events.xml
```

## Status mapping

| pytest outcome              | OTR status  | notes                          |
|-----------------------------|-------------|--------------------------------|
| passed                      | SUCCESSFUL  |                                |
| skipped                     | SKIPPED     | reason = skip reason           |
| failed (call)               | FAILED      | reason = longreprtext          |
| failed (setup/teardown)     | ERRORED     | reason = longreprtext          |
| xfail (failed as expected)  | SKIPPED     | reason = "xfail: ..."          |
| xpass (passed unexpectedly) | FAILED      | reason = "XPASS: ..."          |
| collection error            | ABORTED     | container-level                |

Captured stdout/stderr of each test is attached as `<output>` elements
under `<attachments>`.

## Known limitations

- Containers are file-level only (classes are not separate containers).
- No CI consumer supports OTR yet (Codecov: see codecov/feedback#857).
- Schema is still 0.2.x; output targets events-0.2.0.xsd.

## Development

```
pip install -e ".[test]"
python -m pytest tests/
```

## License

Apache-2.0. OTR is a format specification of the JUnit team
(ota4j-team/open-test-reporting), Apache-2.0.
