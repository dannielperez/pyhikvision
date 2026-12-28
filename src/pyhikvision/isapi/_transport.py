"""HTTP adapter that measures how long opening connections takes."""

from __future__ import annotations

import time

from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPConnection, HTTPSConnection
from urllib3.connectionpool import HTTPConnectionPool, HTTPSConnectionPool


class TimedAdapter(HTTPAdapter):
    """Add up the seconds spent on TCP and TLS setup, failed attempts included."""

    def __init__(self) -> None:
        self.connect_seconds = 0.0
        super().__init__()

    def init_poolmanager(self, *args, **kwargs) -> None:
        super().init_poolmanager(*args, **kwargs)
        adapter = self

        def timed(connection_class):
            class Timed(connection_class):
                def connect(self) -> None:
                    started = time.perf_counter()
                    try:
                        super().connect()
                    finally:
                        adapter.connect_seconds += time.perf_counter() - started

            return Timed

        class HttpPool(HTTPConnectionPool):
            ConnectionCls = timed(HTTPConnection)

        class HttpsPool(HTTPSConnectionPool):
            ConnectionCls = timed(HTTPSConnection)

        self.poolmanager.pool_classes_by_scheme = {
            "http": HttpPool,
            "https": HttpsPool,
        }
