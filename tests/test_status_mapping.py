import re


def _statuses(content: str) -> list[str]:
    return re.findall(r'<result status="([^"]+)"', content)


def test_status_mapping(pytester):
    pytester.makepyfile(
        test_all="""
        import pytest

        def test_passed():
            assert True

        def test_failed():
            assert False

        @pytest.mark.skip(reason="no thanks")
        def test_skipped():
            pass

        def test_error():
            raise ZeroDivisionError()

        @pytest.mark.xfail(reason="known bug")
        def test_xfailed():
            assert False

        @pytest.mark.xfail(reason="should fail")
        def test_xpassed():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml", "-rx")
    assert result.ret != 0
    content = (pytester.path / "events.xml").read_text()
    statuses = _statuses(content)
    assert statuses.count("SUCCESSFUL") == 3  # test_passed + 模块容器 + 根容器
    assert statuses.count("FAILED") == 3  # test_failed + test_error(断言体异常→FAILED)+ test_xpassed
    assert statuses.count("SKIPPED") == 2  # test_skipped + test_xfailed
    assert "no thanks" in content
    assert "XPASS:" in content


def test_setup_error_is_error_status(pytester):
    pytester.makepyfile(
        test_setup="""
        import pytest

        @pytest.fixture
        def broken():
            raise RuntimeError("fixture boom")
            yield

        def test_uses_broken(broken):
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret != 0
    content = (pytester.path / "events.xml").read_text()
    assert "ERRORED" in content
    assert "fixture boom" in content


def test_collection_error_aborts_container(pytester):
    pytester.makepyfile(
        test_ok="""
        def test_ok():
            pass
        """,
        test_broken="raise SyntaxError('bad syntax')",
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret != 0
    content = (pytester.path / "events.xml").read_text()
    assert "ABORTED" in content