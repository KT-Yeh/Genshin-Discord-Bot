from datetime import datetime, timedelta

from genshin_py.auto_task.realtime_notes.common import cal_next_check_time


def test_realtime_note_schedule_calculates_next_threshold_check() -> None:
    before = cal_next_check_time(timedelta(hours=30), 24)
    after = cal_next_check_time(timedelta(hours=4), 24)

    assert 5.9 < (before - datetime.now()).total_seconds() / 3600 < 6.1
    assert 3.9 < (after - datetime.now()).total_seconds() / 3600 < 4.1
