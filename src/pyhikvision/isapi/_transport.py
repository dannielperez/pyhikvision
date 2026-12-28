"""HTTP adapter that measures how long opening connections takes."""

from __future__ import annotations

import time

import urllib3
from requests.adapters import HTTPAdapter


class _Clock:
    """Seconds spent on TCP and TLS setup, failed attempts included."""

    seconds = 0.0


class _TimedConnect:
    clock: _Clock

    def connect(self) -> None:
        started = time.perf_counter()
        try:
            super().connect()
        finally:
            self.clock.seconds += time.perf_counter() - started


class _TimedPool:
    clock: _Clock

    def _new_conn(self):
        connection = super()._new_conn()
        connection.clock = self.clock
        return connection


# These names appear in error messages, so they stay the same as in urllib3.
class HTTPConnection(_TimedConnect, urllib3.connection.HTTPConnection):
    pass


class HTTPSConnection(_TimedConnect, urllib3.connection.HTTPSConnection):
    pass


class HTTPConnectionPool(_TimedPool, urllib3.HTTPConnectionPool):
    ConnectionCls = HTTPConnection


class HTTPSConnectionPool(_TimedPool, urllib3.HTTPSConnectionPool):
    ConnectionCls = HTTPSConnection


def _factory(pool_class, clock: _Clock):
    def create(host, port, **options):
        pool = pool_class(host, port, **options)
        pool.clock = clock
        return pool

    return create


class TimedAdapter(HTTPAdapter):
    """The standard adapter, with a clock. Connections through a proxy are not timed."""

    def __init__(self) -> None:
        self._clock = _Clock()
        super().__init__()

    @property
    def connect_seconds(self) -> float:
        return self._clock.seconds

    def init_poolmanager(self, *args, **kwargs) -> None:
        super().init_poolmanager(*args, **kwargs)
        self.poolmanager.pool_classes_by_scheme = {
            "http": _factory(HTTPConnectionPool, self._clock),
            "https": _factory(HTTPSConnectionPool, self._clock),
        }
