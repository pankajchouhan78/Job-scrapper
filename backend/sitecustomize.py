"""Project-wide Python startup tweaks.

Auto-imported by Python at startup (if found on sys.path).

Purpose: ensure UTF-8 stdout/stderr on Windows so cron scripts don't crash when
printing non-ASCII characters.
"""

from __future__ import annotations

import sys


def _force_utf8(stream) -> None:
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


_force_utf8(sys.stdout)
_force_utf8(sys.stderr)
