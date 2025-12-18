from attendance.parser import expand_course_attendance
import pandas as pd
from pathlib import Path

p = Path('excel/sourceData.xlsx')
if not p.exists():
    raise SystemExit(f"输入文件不存在: {p}")

df = pd.read_excel(p)
exp = expand_course_attendance(df, course_col='课程名称', date_col='日期', attend_col='考勤情况')
exp['date'] = pd.to_datetime(exp['date']).dt.strftime('%Y-%m-%d')

course = '工业互联网基础'
sub = exp[exp['class'] == course]
print(f'Total expanded rows for course {course}:', len(sub))

# pivot per student per status
grp = sub.groupby(['name', 'status']).agg(
    total_hours=('hours', 'sum'),
    occurrences=('hours', lambda x: int(x.sum() / 2)),
    dates=('date', lambda x: ','.join(sorted(set(x))))
).reset_index()

print('\nPer-student per-status summary:')
print(grp.to_string(index=False, justify='left'))

# also print combined absent (旷课+请假)
combined = sub[sub['status'].isin(['旷课', '请假'])].groupby('name').agg(
    total_hours=('hours', 'sum'),
    occurrences=('hours', lambda x: int(x.sum() / 2)),
    dates=('date', lambda x: ','.join(sorted(set(x))))
).reset_index()

print('\nCombined (旷课+请假) per student:')
print(combined.to_string(index=False, justify='left'))
