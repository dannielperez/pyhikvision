# Changelog

All notable changes to **pyhikvision** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `HikClient.connect_seconds` and `IsapiClient.connect_seconds`: the time spent opening TCP and TLS
  connections, failed attempts included, so a caller can tell a slow network from a slow recorder.
  Requests, retries and timeouts are unchanged. Connections through a proxy are not timed.
- `HikTimeoutError`, a kind of `HikUnreachableError`, when a connection or answer took too long.

### Fixed
- **RTSP capture now respects the recorder's advertised stream inventory.**
  `snapshot_rtsp(stream="auto")` selects an enabled substream when present and
  the enabled main stream otherwise, within one shared timeout budget. This
  supports hybrid inputs that expose `1601` but no `1602`. The frame grab also
  removes probe settings that caused valid Hikvision streams to fail before
  codec discovery completed.
- **Password rotation now refuses unsupported salted uploads actionably.**
  `IsapiClient.set_user_password()` pre-flights the device security capability
  and raises `HikUnsupportedPasswordEncodingError` before any PUT when the
  firmware mandates a salted `securityVersion` upload. Older, missing, and
  unreadable capability endpoints fail open to the unchanged plaintext PUT.
- **`HikClient` now forwards channel enumeration.** The facade delegates
  explicitly and has no `__getattr__` passthrough, so `input_proxy_channels()`,
  `video_input_channels()` and `channels()` shipped on `IsapiClient` but were
  unreachable through `HikClient` — the class most consumers hold. Calling them
  raised `AttributeError`, which a caller's broad error handler would report as
  an ordinary connection failure, so a healthy recorder looked unreachable.
  Added `tests/test_client_facade.py` pinning every delegated method in both
  directions (facade forwards it, implementation still has it) plus kwarg
  forwarding, so the facade cannot silently fall behind the implementation
  again.

### Added
- **Channel enumeration.** `IsapiClient.input_proxy_channels()` (the IP cameras
  an NVR has adopted, `GET /ISAPI/ContentMgmt/InputProxy/channels`),
  `video_input_channels()` (the device's own local inputs,
  `GET /ISAPI/System/Video/inputs/channels`), and `channels()` which merges both
  families and de-duplicates by `(kind, id)`.
- `ChannelInfo` public dataclass — typed row carrying `id`, `name`, `online`,
  `source_ip`, `source_port`, `source_channel`, `protocol`, and `kind`.
- Optional `with_status=True` merges `online` flags from
  `GET /ISAPI/ContentMgmt/InputProxy/channels/status`. Without it `online` stays
  `None` so a caller can tell "offline" from "not asked".
- Every enumeration call accepts an explicit `timeout` that overrides the client
  default for that request only.

  Degradation is deliberate: a device implementing only one channel family is
  fine (the missing family is skipped), a missing/failing status endpoint leaves
  `online` unknown rather than failing enumeration, and rows without a usable
  integer `id` are skipped rather than guessed at. `channels()` raises only when
  BOTH families fail, so a broken device never looks like one with no cameras.
  Parsing is namespace-agnostic (`hikvision.com` and `std-cgi.com` both seen in
  the field).

  Fixtures follow the ISAPI 2.x specification rather than a single captured
  firmware; live validation against a recorder is deliberately out of scope for
  this change.
- Guarded `get_line_detection` and `set_line_detection` ISAPI operations with
  normalized-coordinate validation, XML-preserving updates, no-op suppression,
  and optional read-back verification.
- `LineDetectionConfig` public dataclass.

## [0.1.0] — 2026-04-26

### Added
- Initial release.
- `IsapiClient` — pure-Python Hikvision ISAPI client (HTTP Digest + Basic
  fallback). Endpoints: `deviceInfo`, `Network/interfaces/{n}/ipAddress`
  (GET/PUT), `System/reboot`.
- `HikClient` — high-level facade defaulting to ISAPI.
- `batch_set_ip` — parallel IP-migration helper with serial submit + parallel
  TCP verification (new-up-old-down rule + transitional 30s old-closed
  fallback).
- `pyhik` CLI with `info`, `set-ip`, and `batch` subcommands.
- `netsdk` backend skeleton with availability detection
  (`HIKVISION_SDK_DIR` / `binaries/linux/<arch>/`); methods raise
  `NotImplementedError` until the HCNetSDK bindings are wired up.
- Smoke test suite (`tests/test_smoke.py`).
