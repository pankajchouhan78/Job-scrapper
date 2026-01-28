"""Manual/local smoke runner for cron scrapers.

This file used to import modules incorrectly (e.g. `import alljobs`) which fails
when executed as `python -m cron.test`. It is intentionally defensive now.

Run:
    (from backend/) python -m cron.test
"""

from __future__ import annotations

import importlib


def _try_call(dotted: str):
    """Import and call a no-arg function by dotted path, printing failures."""
    try:
        mod_name, fn_name = dotted.rsplit(".", 1)
        mod = importlib.import_module(mod_name)
        fn = getattr(mod, fn_name)
        fn()
        print(f"✅ {dotted}")
    except Exception as e:
        print(f"❌ {dotted}: {e}")


if __name__ == "__main__":
    # Keep this list small/explicit; running all scrapers in one process is slow.
    _try_call("cron.alljobs.alljobs")
    _try_call("cron.djangogigs.djangogigs")
    _try_call("cron.remotive.remotive")
    _try_call("cron.skyworker.skywoker")
    _try_call("cron.talent.talent")
    _try_call("cron.weworkremotely.weworkermotely")
