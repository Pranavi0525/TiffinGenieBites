from datetime import datetime
from app.services import is_open

def test_hours_past_midnight():
    r = {"open_hours": "18:00-02:00", "is_open": 1}
    assert is_open(r, datetime(2026, 12, 26, 1, 0))
    assert not is_open(r, datetime(2026, 12, 26, 12, 0))
