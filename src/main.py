import argparse
from pathlib import Path
import pandas as pd

from attendance.io import read_excel
from attendance.analysis import analyze_attendance
from attendance.report import export_offenders_to_excel


def greet() -> str:
    return "Hello AutoExcel"


def main():
    parser = argparse.ArgumentParser(description="Analyze student attendance from Excel")
    parser.add_argument("input", help="Input Excel file path")
    parser.add_argument("--threshold", type=float, default=10.0, help="Threshold absent sessions (节) to report")
    parser.add_argument("--default-hours", type=float, default=2.0, help="Hours per session (每节课时数)，用于将节数转换为课时")
    parser.add_argument("--out", default="reports/offenders.xlsx", help="Output Excel path for offenders report")
    parser.add_argument(
        "--absent-statuses",
        help="Comma-separated list of status values (中文或英文) that count as absent, e.g. '旷课,请假',",
        default=None,
    )
    args = parser.parse_args()

    inp = Path(args.input)
    if not inp.exists():
        raise SystemExit(f"输入文件不存在: {inp}")

    df = read_excel(str(inp))
    # 如果这是课程级表（课程名称/日期/考勤情况），尝试展开成学生级记录
    # 识别常见中文列名
    cols_lower = [str(c).lower() for c in df.columns]
    # detect course-level sheet by checking presence of common column names (case-insensitive)
    patterns = ["课程名称", "课程名", "course", "课程", "考勤情况", "考勤", "attendance"]
    if any(p.lower() in cols_lower for p in patterns):
        try:
            from attendance.parser import expand_course_attendance

            # choose columns by matching lowercased names
            course_col = next((c for c in df.columns if str(c).lower() in ["课程名称", "课程名", "course", "课程"]), df.columns[0])
            date_col = next((c for c in df.columns if str(c).lower() in ["日期", "date"]), df.columns[1] if len(df.columns) > 1 else df.columns[0])
            attend_col = next((c for c in df.columns if str(c).lower() in ["考勤情况", "考勤", "attendance"]), df.columns[2] if len(df.columns) > 2 else df.columns[-1])
            df = expand_course_attendance(df, course_col=course_col, date_col=date_col, attend_col=attend_col)
        except Exception:
            # 若解析失败，继续使用原始 df
            pass

    absent_statuses = None
    if args.absent_statuses:
        absent_statuses = [s.strip() for s in args.absent_statuses.split(",") if s.strip()]

    # 如果 df 已经展开为学生级（包含 'status' 和 'name' 列），使用课程级报表生成器
    if 'status' in df.columns and 'name' in df.columns and 'class' in df.columns:
        from attendance.report import generate_course_report

        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        generate_course_report(df, str(outp), threshold_sessions=int(args.threshold), hours_per_session=args.default_hours)
        print(f"已生成课程级分析报表: {outp}")
        return

    # 否则按原有方式聚合缺勤并导出 offenders 表
    # CLI threshold is in sessions (节). Per requirement 1次=2课时=2节 and 1节=1课时,
    # we treat threshold (节) as等同于课时数；因此 threshold_hours = args.threshold
    threshold_hours = args.threshold
    offenders = analyze_attendance(
        df, default_hours_per_session=args.default_hours, threshold_hours=threshold_hours, absent_values=absent_statuses
    )

    outp = Path(args.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    export_offenders_to_excel(offenders, str(outp), hours_per_session=args.default_hours)

    if offenders.empty:
        print("未发现超过阈值的缺勤学生。")
    else:
        print(f"已导出 {len(offenders)} 名超限学生到: {outp}")


if __name__ == "__main__":
    main()
