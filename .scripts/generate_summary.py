import pandas as pd
from pathlib import Path
from attendance.parser import expand_course_attendance

p = Path('excel/sourceData.xlsx')
if not p.exists():
    raise SystemExit('input not found')

df = pd.read_excel(p)
exp = expand_course_attendance(df, course_col='课程名称', date_col='日期', attend_col='考勤情况')
# compute per-student sums across all courses
agg_absent = exp[exp['status']=='旷课'].groupby('name').agg(旷课_节数=('hours','sum'))
agg_leave = exp[exp['status']=='请假'].groupby('name').agg(请假_节数=('hours','sum'))
combined = exp[exp['status'].isin(['旷课','请假'])].groupby('name').agg(缺勤_节数=('hours','sum'))

summary = pd.concat([agg_absent, agg_leave, combined], axis=1).fillna(0).astype(int).reset_index()
# save
out = Path('reports/final_report_summary.xlsx')
out.parent.mkdir(parents=True, exist_ok=True)
with pd.ExcelWriter(out, engine='openpyxl') as writer:
    summary.to_excel(writer, sheet_name='summary', index=False)
print('Wrote summary to', out)
print(summary.sort_values('缺勤_节数', ascending=False).head(20).to_string(index=False))
