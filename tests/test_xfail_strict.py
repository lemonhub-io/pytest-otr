def test_strict_xpass_marked_as_failed_with_xpass_strict_reason(pytester):
    pytester.makepyfile(
        test_strict="""
        import pytest

        @pytest.mark.xfail(strict=True)
        def test_unexpectedly_passes():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 1  # strict xfail 使测试失败
    content = (pytester.path / "events.xml").read_text()
    assert 'status="FAILED"' in content
    assert "[XPASS(strict)]" in content


def test_strict_xpass_with_reason(pytester):
    pytester.makepyfile(
        test_strict="""
        import pytest

        @pytest.mark.xfail(strict=True, reason="known bug #1")
        def test_unexpectedly_passes():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 1
    content = (pytester.path / "events.xml").read_text()
    assert "[XPASS(strict)] known bug #1" in content


def test_non_strict_xpass_marked_as_failed_with_xpass_reason(pytester):
    pytester.makepyfile(
        test_xpass="""
        import pytest

        @pytest.mark.xfail
        def test_unexpectedly_passes():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    content = (pytester.path / "events.xml").read_text()
    assert 'status="FAILED"' in content
    assert "XPASS:" in content
    assert "[XPASS(strict)]" not in content