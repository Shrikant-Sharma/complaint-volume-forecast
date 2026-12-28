import pytest

import forecast


def test_missing_source_week(tmp_path):
    path = tmp_path / "raw.csv"
    path.write_text("week,product,count\n2026-12-07,Mortgage,5\n2026-12-21,Mortgage,8\n")
    with pytest.raises(ValueError, match="2026-12-14"):
        forecast.load_weekly(path)
