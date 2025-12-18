import pandas as pd
from attendance.analysis import analyze_attendance


def make_df():
    data = {
        "student_id": [1, 1, 2, 2, 3],
        "name": ["A", "A", "B", "B", "C"],
        "class": ["1A", "1A", "1A", "1A", "1B"],
        "date": ["2025-12-01", "2025-12-02", "2025-12-01", "2025-12-03", "2025-12-01"],
        "status": ["absent", "present", "absent", "absent", "present"],
        "hours": [2, 0, 1, 2, 0],
    }
    return pd.DataFrame(data)


def test_analyze_offenders():
    df = make_df()
    offenders = analyze_attendance(df, threshold_hours=2.5)
    # 学生 1 缺勤 2 小时 -> 不超过
    # 学生 2 缺勤 3 小时 -> 超过阈值
    assert len(offenders) == 1
    row = offenders.iloc[0]
    assert row["student_id"] == 2
    assert float(row["total_absent_hours"]) == 3
    assert "2025-12-01" in row["absent_dates"]
    assert "2025-12-03" in row["absent_dates"]
