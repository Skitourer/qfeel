from datetime import datetime

from qfeel.logfiles import (
    DEBUG_LOGS_KEPT,
    NORMAL_LOG_NAME,
    debug_logs_to_delete,
    is_debug_log,
    log_name,
)

STARTED = datetime(2026, 1, 15, 9, 26, 50)


def test_normal_runs_share_one_log() -> None:
    assert log_name(False, STARTED) == NORMAL_LOG_NAME


def test_debug_run_gets_a_dated_log() -> None:
    name = log_name(True, STARTED)
    assert name == "qfeel-debug-20260115-092650.log"
    assert is_debug_log(name)
    assert not is_debug_log(NORMAL_LOG_NAME)


def test_debug_log_names_sort_by_start_time() -> None:
    earlier = log_name(True, datetime(2026, 1, 9, 23, 0, 0))
    assert sorted([log_name(True, STARTED), earlier])[0] == earlier


def test_oldest_debug_logs_make_room_for_the_new_one() -> None:
    debug_logs = [f"qfeel-debug-2026011{day}-120000.log" for day in range(7)]
    existing = [*reversed(debug_logs), NORMAL_LOG_NAME, "notes.txt"]
    deleted = debug_logs_to_delete(existing)
    assert deleted == debug_logs[: 7 - (DEBUG_LOGS_KEPT - 1)]


def test_nothing_deleted_below_the_limit() -> None:
    assert debug_logs_to_delete([NORMAL_LOG_NAME, log_name(True, STARTED)]) == []
