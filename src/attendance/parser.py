from typing import List, Dict
import re
import pandas as pd

TAGS = ["迟到:", "早退:", "旷课:", "请假:"]
CHINESE_TO_EN = {"迟到": "late", "早退": "early_leave", "旷课": "absent", "请假": "leave"}


def _find_tag_positions(s: str) -> List[Dict]:
    positions = []
    for tag in TAGS:
        start = 0
        while True:
            idx = s.find(tag, start)
            if idx == -1:
                break
            positions.append({"tag": tag, "pos": idx})
            start = idx + len(tag)
    positions.sort(key=lambda x: x["pos"])
    return positions


def _split_names(segment: str) -> List[str]:
    # 常见分隔符有：、 , ; / 空格
    names = re.split(r"[、,;\/\s]+", segment)
    names = [n.strip() for n in names if n.strip()]
    return names


def expand_course_attendance(df: pd.DataFrame, course_col: str = "课程名称", date_col: str = "日期", attend_col: str = "考勤情况") -> pd.DataFrame:
    """把每行课程级考勤展开为多行：每个学生一行，包含字段：`course`,`date`,`name`,`status`。

    输入 df 假定原始列名为中文或英文，函数会直接使用传入的列名。
    """
    records = []
    for _, row in df.iterrows():
        course = row.get(course_col)
        date = row.get(date_col)
        attend = row.get(attend_col)
        if pd.isna(attend):
            continue
        s = str(attend).strip()
        positions = _find_tag_positions(s)
        if not positions:
            # 没有标签，整段视为未分类的名字——无法判定状态，忽略
            continue
        # 提取 segments between tags
        for i, p in enumerate(positions):
            tag = p["tag"]
            start = p["pos"] + len(tag)
            end = positions[i + 1]["pos"] if i + 1 < len(positions) else len(s)
            segment = s[start:end]
            names = _split_names(segment)
            status_ch = tag[:-1]  # 去掉冒号
            status_en = CHINESE_TO_EN.get(status_ch, status_ch)
            for name in names:
                records.append({
                    "student_id": None,
                    "name": name,
                    "class": course,
                    "date": date,
                    "status": status_ch,
                    # 题主说明：每次课程为 2 课时，旷课/请假计为 2 课时，迟到/早退计为 0
                    "hours": 2.0 if status_ch in ["旷课", "请假"] else 0.0,
                })
    if not records:
        return pd.DataFrame(columns=["student_id", "name", "class", "date", "status", "hours"])
    return pd.DataFrame.from_records(records)
