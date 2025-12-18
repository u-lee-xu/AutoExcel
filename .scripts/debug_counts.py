import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd
from attendance.parser import expand_course_attendance

EXCEL = os.path.join('excel', 'sourceData.xlsx')
if not os.path.exists(EXCEL):
    print('input not found:', EXCEL)
    raise SystemExit(1)

raw = pd.read_excel(EXCEL, engine='openpyxl')
# detect columns
course_col = next((c for c in raw.columns if str(c).lower() in ['课程名称','课程名','course','课程']), raw.columns[0])
date_col = next((c for c in raw.columns if str(c).lower() in ['日期','date']), raw.columns[1] if len(raw.columns)>1 else raw.columns[0])
attend_col = next((c for c in raw.columns if str(c).lower() in ['考勤情况','考勤','attendance']), raw.columns[2] if len(raw.columns)>2 else raw.columns[-1])

expanded = expand_course_attendance(raw, course_col=course_col, date_col=date_col, attend_col=attend_col)
if expanded.empty:
    print('no student-level records parsed')
    raise SystemExit(0)

subset = expanded[expanded['status'].isin(['旷课','请假'])].copy()
agg = subset.groupby('name').agg(total_hours=('hours','sum'), dates=('date', lambda x: ','.join(sorted({pd.to_datetime(d).strftime('%Y-%m-%d') for d in x}))))
agg = agg.reset_index()
# sessions equal to total_hours
agg['sessions'] = agg['total_hours'].astype(int)
# occurrences = sessions / 2
agg['occurrences'] = (agg['sessions'] / 2).astype(float)

agg_sorted = agg.sort_values(['occurrences','sessions'], ascending=[False,False])
print(agg_sorted.to_string(index=False))
print('\nStudents with occurrences > 5:')
print(agg_sorted[agg_sorted['occurrences']>5].to_string(index=False))
print('\nStudents with occurrences >=5:')
print(agg_sorted[agg_sorted['occurrences']>=5].to_string(index=False))
