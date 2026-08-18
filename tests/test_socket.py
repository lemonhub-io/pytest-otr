import socket
import threading

from tests.test_containers import EVENTS_NS


def _start_listener():
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    received = []

    def accept():
        conn, _ = listener.accept()
        data = b""
        while True:
            chunk = conn.recv(65536)
            if not chunk:
                break
            data += chunk
        received.append(data.decode("utf-8"))
        conn.close()
        listener.close()

    thread = threading.Thread(target=accept, daemon=True)
    thread.start()
    return port, received, thread


def test_socket_streaming(pytester):
    pytester.makepyfile(
        test_sock="""
        def test_passes():
            assert True

        def test_fails():
            assert False
        """
    )
    port, received, thread = _start_listener()
    result = pytester.runpytest("--otr-socket", str(port), "-p", "no:cacheprovider")
    thread.join(timeout=10)
    assert result.ret == 1
    assert len(received) == 1
    xml = received[0]
    assert xml.startswith('<?xml version="1.0"')
    assert f"{{{EVENTS_NS}}}started" or "<e:started" in xml
    assert "test_passes" in xml
    assert "test_fails" in xml
    assert 'status="FAILED"' in xml
    assert xml.rstrip().endswith("</e:events>")
    assert not received[0].endswith("</e:events>unfinished")  # 完整闭合


def test_socket_mutually_exclusive_with_file_report(pytester):
    port, _, thread = _start_listener()
    result = pytester.runpytest("--otr-report", "events.xml", "--otr-socket", str(port))
    thread.join(timeout=10)
    assert result.ret == 4  # usage error (pytest 9: ExitCode.USAGE_ERROR)
    assert "specify either" in result.stderr.str() or "specify either" in result.stdout.str()
    assert not (pytester.path / "events.xml").exists()


def test_socket_unreachable_degrades_gracefully(pytester):
    pytester.makepyfile(test_sock="def test_ok():\n    assert True\n")
    result = pytester.runpytest_subprocess("--otr-socket", "1")  # 端口 1 必然拒绝连接
    assert result.ret == 0
    assert "cannot connect" in result.stderr.str()