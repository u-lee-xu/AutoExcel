import pandas as pd
from typing import List, Optional


def analyze_attendance(
    df: pd.DataFrame,
    absent_values: Optional[List[str]] = None,
    date_col: str = "date",
    student_id_col: str = "student_id",
    name_col: str = "name",
    class_col: str = "class",
    status_col: str = "status",
    hours_col: Optional[str] = "hours",
    default_hours_per_session: float = 1.0,
    threshold_hours: float = 8.0,
) -> pd.DataFrame:
    """分析考勤，返回超过 `threshold_hours` 的学生表格。

    返回 DataFrame 含列：`student_id`, `name`, `class`, `total_absent_hours`, `absent_dates`（以逗号分隔）
    """
    if absent_values is None:
        # 默认把中文的“旷课”和“请假”计为缺勤
        absent_values = ["旷课", "请假", "absent", "缺勤", "a", "abs"]

    d = df.copy()
    # 统一列小写以便查找
    d.columns = [c.lower() for c in d.columns]

    # 必要列检查
    for col in [date_col, student_id_col, status_col]:
        if col not in d.columns:
            raise ValueError(f"缺少必要列: {col}")

    # 解析日期
    d[date_col] = pd.to_datetime(d[date_col])

    # 统一 status 小写
    d[status_col] = d[status_col].astype(str).str.lower()

    # 计算缺勤课时数
    if hours_col and hours_col in d.columns:
        d["_absent_hours"] = pd.to_numeric(d[hours_col], errors="coerce").fillna(default_hours_per_session)
    else:
        d["_absent_hours"] = default_hours_per_session

    # 标记缺勤行
    d["_is_absent"] = d[status_col].apply(lambda s: any(a.lower() == s for a in absent_values))

    absent_rows = d[d["_is_absent"]].copy()

    if absent_rows.empty:
        # 返回空的 DataFrame 结构
        return pd.DataFrame(
            columns=[student_id_col, name_col, class_col, "total_absent_hours", "absent_dates"]
        )

    # 分组聚合
    grouped = (
        absent_rows.groupby([student_id_col, name_col, class_col])
        .agg(
            total_absent_hours=("_absent_hours", "sum"),
            absent_dates=(date_col, lambda x: ",".join(sorted({d.strftime("%Y-%m-%d") for d in x}))),
        )
        .reset_index()
    )

    # 过滤超过阈值
    offenders = grouped[grouped["total_absent_hours"] > threshold_hours].copy()

    # 按缺勤时长降序
    offenders = offenders.sort_values("total_absent_hours", ascending=False)

    return offenders
