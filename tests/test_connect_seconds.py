import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from pyhikvision import HikClient, HikTimeoutError, HikUnreachableError

XML = b"<DeviceInfo><model>DS-1</model></DeviceInfo>"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        time.sleep(0.05)
        self.send_response(200)
        self.send_header("Content-Length", str(len(XML)))
        self.end_headers()
        self.wfile.write(XML)

    def log_message(self, *args):
        pass


@pytest.fixture
def port():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_port
    server.shutdown()
    server.server_close()


def test_only_connecting_is_counted(port):
    with HikClient("127.0.0.1", "admin", "x", port=port) as client:
        assert client.connect_seconds == 0
        assert client.device_info().model == "DS-1"
        first = client.connect_seconds
        # The answer took 50 ms; opening a local connection takes far less.
        assert 0 < first < 0.05
        client.device_info()
        assert client.connect_seconds == first  # The connection was reused.


def test_a_failed_connection_is_counted(monkeypatch):
    def slow_refusal(*args, **kwargs):
        time.sleep(0.03)
        raise ConnectionRefusedError

    monkeypatch.setattr(socket.socket, "connect", slow_refusal)
    with HikClient("127.0.0.1", "admin", "x", port=9) as client:
        with pytest.raises(HikUnreachableError) as raised:
            client.device_info()
        assert not isinstance(raised.value, HikTimeoutError)
        # The text that ends up in logs names the usual urllib3 classes.
        assert "HTTPConnectionPool(host=" in str(raised.value)
        assert client.connect_seconds >= 0.03


def test_two_clients_do_not_share_their_time(port):
    with HikClient("127.0.0.1", "admin", "x", port=port) as used:
        used.device_info()
        with HikClient("127.0.0.1", "admin", "x", port=port) as unused:
            assert unused.connect_seconds == 0


def test_a_slow_answer_is_a_timeout_and_still_unreachable(port):
    with HikClient("127.0.0.1", "admin", "x", port=port, timeout=0.01) as client:
        with pytest.raises(HikTimeoutError) as raised:
            client.device_info()
    assert isinstance(raised.value, HikUnreachableError)
