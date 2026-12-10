"""Log file names: one file for normal runs, a dated file per debug run (pure)."""

from collections.abc import Iterable
from datetime import datetime

NORMAL_LOG_NAME = "qfeel.log"
DEBUG_LOG_PREFIX = "qfeel-debug-"
DEBUG_LOG_SUFFIX = ".log"
# Debug logs kept, the new one included: a debug flight log must survive later runs
# until the user attaches it to an issue, without filling the disk (about 1 MB per
# 10 minutes of flight).
DEBUG_LOGS_KEPT = 5


def log_name(debug: bool, started: datetime) -> str:
    """Name of the log file of a run started at ``started``."""
    if not debug:
        return NORMAL_LOG_NAME
    # Year first so that sorting the names sorts the runs by start time.
    return f"{DEBUG_LOG_PREFIX}{started:%Y%m%d-%H%M%S}{DEBUG_LOG_SUFFIX}"


def is_debug_log(name: str) -> bool:
    """Whether ``name`` is a debug log written by ``log_name``."""
    return name.startswith(DEBUG_LOG_PREFIX) and name.endswith(DEBUG_LOG_SUFFIX)


def debug_logs_to_delete(existing_names: Iterable[str]) -> list[str]:
    """Oldest debug logs to delete before a debug run, so that it leaves the kept number."""
    debug_logs = sorted(name for name in existing_names if is_debug_log(name))
    excess = len(debug_logs) - (DEBUG_LOGS_KEPT - 1)
    return debug_logs[:excess] if excess > 0 else []
