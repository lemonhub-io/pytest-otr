import xml.etree.ElementTree as ET

EVENTS_NS = "https://schemas.opentest4j.org/reporting/events/0.2.0"


def _parse(path):
    return ET.parse(str(path)).getroot()


def _started_map(root):
    return {
        e.attrib["id"]: e
        for e in root
        if e.tag == f"{{{EVENTS_NS}}}started"
    }


def _finished_ids(root):
    return [
        e.attrib["id"]
        for e in root
        if e.tag == f"{{{EVENTS_NS}}}finished"
    ]


def test_class_container_hierarchy(pytester):
    pytester.makepyfile(
        test_cls="""
        class TestBar:
            def test_in_class(self):
                assert True

        def test_module_level():
            assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    root = _parse(pytester.path / "events.xml")
    started = _started_map(root)
    names = {e.attrib["name"] for e in started.values()}
    assert names == {"pytest session", "test_cls.py", "TestBar", "test_in_class", "test_module_level"}

    module = next(e for e in started.values() if e.attrib["name"] == "test_cls.py")
    bar = next(e for e in started.values() if e.attrib["name"] == "TestBar")
    assert started[bar.attrib["parentId"]].attrib["name"] == "test_cls.py"  # 类挂模块下
    in_class = next(e for e in started.values() if e.attrib["name"] == "test_in_class")
    assert started[in_class.attrib["parentId"]].attrib["name"] == "TestBar"  # 测试挂类下
    module_level = next(e for e in started.values() if e.attrib["name"] == "test_module_level")
    assert started[module_level.attrib["parentId"]].attrib["name"] == "test_cls.py"  # 模块级测试挂模块下


def test_container_finish_order_children_before_parents(pytester):
    pytester.makepyfile(
        test_cls="""
        class TestBar:
            def test_a(self):
                assert True
        """
    )
    result = pytester.runpytest("--otr-report", "events.xml")
    assert result.ret == 0
    root = _parse(pytester.path / "events.xml")
    started = _started_map(root)
    finished = _finished_ids(root)
    bar_id = next(
        e.attrib["id"] for e in started.values() if e.attrib["name"] == "TestBar"
    )
    module_id = next(
        e.attrib["id"] for e in started.values() if e.attrib["name"] == "test_cls.py"
    )
    root_id = next(
        e.attrib["id"] for e in started.values() if e.attrib["name"] == "pytest session"
    )
    # 收尾顺序:测试 → 类 → 模块 → 根
    assert finished.index(bar_id) < finished.index(module_id) < finished.index(root_id)