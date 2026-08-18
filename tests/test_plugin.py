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


def test_report_contains_session_and_module_containers(pytester):
    pytester.makepyfile(
        test_foo="""
        def test_passes():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    content = (pytester.path / "events.xml").read_text()
    assert 'name="pytest session"' in content
    assert "test_foo.py" in content


def test_module_container_created_once(pytester):
    pytester.makepyfile(
        test_foo="""
        def test_a():
            assert True

        def test_b():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    content = (pytester.path / "events.xml").read_text()
    assert content.count('name="test_foo.py"') == 1  # 容器只创建一次(started 带 name;finished 无 name)
    assert content.count("<e:started") == 4  # 根容器 + 模块容器 + 2 个测试