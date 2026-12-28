"""High-level :class:`HikClient` facade — defaults to ISAPI.

Choose backend explicitly with ``backend="isapi" | "netsdk"``. NetSDK is
Linux-only and currently only covers SDK-bound operations not in ISAPI.
"""

from __future__ import annotations

from typing import Optional

from .isapi.client import IsapiClient
from .models import ChannelInfo, DeviceInfo, LineDetectionConfig, NetworkConfig


class HikClient:
    """Backend-aware Hikvision client.

    Currently delegates everything to ISAPI. NetSDK methods raise
    :class:`NotImplementedError` until the bindings are wired up — this
    matches the merged-roadmap intent without forcing native deps on
    every consumer.
    """

    def __init__(
        self,
        host: str,
        user: str,
        password: str,
        *,
        backend: str = "isapi",
        port: Optional[int] = None,
        scheme: str = "http",
        timeout: float = 10.0,
        verify_tls: bool = False,
        interface_id: int = 1,
        rtsp_port: int = 554,
    ) -> None:
        self.backend = backend.lower()
        if self.backend == "isapi":
            self._impl = IsapiClient(
                host,
                user,
                password,
                port=port,
                scheme=scheme,
                timeout=timeout,
                verify_tls=verify_tls,
                interface_id=interface_id,
                rtsp_port=rtsp_port,
            )
        elif self.backend == "netsdk":
            from .netsdk import NetSdkClient

            self._impl = NetSdkClient(host, user, password, port=port or 8000)
        else:
            raise ValueError(f"unknown backend: {backend!r}")

        self.host = host
        self.user = user
        self.password = password

    def __enter__(self):
        if hasattr(self._impl, "__enter__"):
            self._impl.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        if hasattr(self._impl, "__exit__"):
            return self._impl.__exit__(exc_type, exc, tb)
        return False

    def close(self) -> None:
        if hasattr(self._impl, "close"):
            self._impl.close()

    @property
    def connect_seconds(self) -> float:
        """Seconds spent opening connections; 0 when the backend cannot tell."""
        return getattr(self._impl, "connect_seconds", 0.0)

    # ---- delegated API (ISAPI surface) ----
    def device_info(self) -> DeviceInfo:
        return self._impl.device_info()

    def get_network_config(self) -> NetworkConfig:
        return self._impl.get_network_config()

    def set_network_config(self, **kwargs) -> None:
        return self._impl.set_network_config(**kwargs)

    def get_line_detection(self, **kwargs) -> LineDetectionConfig:
        return self._impl.get_line_detection(**kwargs)

    def set_line_detection(self, **kwargs) -> LineDetectionConfig:
        return self._impl.set_line_detection(**kwargs)

    def input_proxy_channels(self, **kwargs) -> list[ChannelInfo]:
        return self._impl.input_proxy_channels(**kwargs)

    def video_input_channels(self, **kwargs) -> list[ChannelInfo]:
        return self._impl.video_input_channels(**kwargs)

    def channels(self, **kwargs) -> list[ChannelInfo]:
        return self._impl.channels(**kwargs)

    def snapshot(self, **kwargs) -> bytes:
        return self._impl.snapshot(**kwargs)

    def rtsp_url(self, **kwargs) -> str:
        return self._impl.rtsp_url(**kwargs)

    def snapshot_rtsp(self, **kwargs) -> bytes:
        return self._impl.snapshot_rtsp(**kwargs)

    def reboot(self) -> None:
        return self._impl.reboot()

    def get_users(self) -> list[dict]:
        return self._impl.get_users()

    def change_password(
        self,
        new_password: str,
        *,
        user_name: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> None:
        """Rotate an account's password (see :meth:`IsapiClient.set_user_password`)."""
        return self._impl.set_user_password(
            new_password, user_name=user_name, user_id=user_id
        )
