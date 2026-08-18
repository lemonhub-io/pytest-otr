def test_writes_events_file_on_flag(pytester):
    pytester.makepyfile(
        """
        def test_passes():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    events = pytester.path / "events.xml"
    assert events.exists()


def test_no_report_without_flag(pytester):
    pytester.makepyfile(
        """
        def test_passes():
            assert True
        """
    )
    result = pytester.runpytest()
    assert result.ret == 0
    assert not (pytester.path / "events.xml").exists()