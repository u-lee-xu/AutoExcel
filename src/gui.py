import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import sys
from typing import Optional

# ensure src on path when running as module
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd
from attendance.parser import expand_course_attendance


def generate_report_excel(expanded_df: pd.DataFrame, out_path: str, threshold_sessions: int = 10, hours_per_session: float = 2.0):
    """按照要求生成结果 Excel：按课程写入“旷课/请假/缺勤”超过阈值的学生及其缺勤日期。"""
    import xlsxwriter

    outp = Path(out_path)
    outp.parent.mkdir(parents=True, exist_ok=True)

    workbook = xlsxwriter.Workbook(str(outp))
    worksheet = workbook.add_worksheet('分析结果')
    bold = workbook.add_format({'bold': True})

    row = 0

    # group by course/class
    for course, g in expanded_df.groupby('class'):
        worksheet.write(row, 0, f'课程名称: {course}', bold)
        row += 1

        # helper to write a section
        def write_section(title, statuses):
            nonlocal row
            worksheet.write(row, 0, title, bold)
            row += 1
            subset = g[g['status'].isin(statuses)].copy()
            if subset.empty:
                worksheet.write(row, 0, '无')
                row += 1
                return

            # group by name
            agg = subset.groupby('name').agg(total_hours=('hours', 'sum'), dates=('date', lambda x: ','.join(sorted({pd.to_datetime(d).strftime('%Y-%m-%d') for d in x}))))
            agg = agg.reset_index()
            # compute sessions
            agg['sessions'] = agg['total_hours'] / hours_per_session
            offenders = agg[agg['sessions'] > threshold_sessions]
            if offenders.empty:
                worksheet.write(row, 0, '无超过阈值的学生')
                row += 1
                return

            for _, r in offenders.iterrows():
                # 写一行：姓名 | sessions(整数) | 日期
                worksheet.write(row, 0, r['name'])
                # 保证写入为整数节数
                try:
                    sess = int(r['sessions'])
                except Exception:
                    sess = int(float(r['sessions']))
                worksheet.write(row, 1, sess)
                worksheet.write(row, 2, r['dates'])
                row += 1

        # 旷课
        write_section('旷课', ['旷课'])
        # 请假
        write_section('请假', ['请假'])
        # 缺勤 = 旷课 + 请假
        write_section('缺勤（旷课+请假）', ['旷课', '请假'])

        # 空行分隔
        row += 1

    workbook.close()


class AttendanceUI:
    def __init__(self, master):
        self.master = master
        master.title('考勤分析工具')

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar(value=str(Path('reports') / 'officers.xlsx'))
        self.threshold = tk.IntVar(value=10)
        self.hours_per_session = tk.DoubleVar(value=2.0)

        tk.Label(master, text='输入 Excel 文件:').grid(row=0, column=0, sticky='w')
        tk.Entry(master, textvariable=self.input_path, width=60).grid(row=0, column=1)
        tk.Button(master, text='选择文件', command=self.browse_input).grid(row=0, column=2)

        tk.Label(master, text='输出 Excel 文件:').grid(row=1, column=0, sticky='w')
        tk.Entry(master, textvariable=self.output_path, width=60).grid(row=1, column=1)
        tk.Button(master, text='选择保存位置', command=self.browse_output).grid(row=1, column=2)

        tk.Label(master, text='阈值（节）:').grid(row=2, column=0, sticky='w')
        tk.Entry(master, textvariable=self.threshold, width=10).grid(row=2, column=1, sticky='w')

        tk.Label(master, text='每节课时数:').grid(row=3, column=0, sticky='w')
        tk.Entry(master, textvariable=self.hours_per_session, width=10).grid(row=3, column=1, sticky='w')

        tk.Button(master, text='分析', command=self.run_analysis, bg='#4CAF50', fg='white').grid(row=4, column=1)

    def browse_input(self):
        p = filedialog.askopenfilename(filetypes=[('Excel files', '*.xlsx;*.xls'), ('All files', '*.*')])
        if p:
            self.input_path.set(p)

    def browse_output(self):
        p = filedialog.asksaveasfilename(defaultextension='.xlsx', filetypes=[('Excel files', '*.xlsx')])
        if p:
            self.output_path.set(p)

    def run_analysis(self):
        inp = self.input_path.get()
        outp = self.output_path.get()
        if not inp:
            messagebox.showerror('错误', '请选择输入文件')
            return
        try:
            df = pd.read_excel(inp, engine='openpyxl')
        except Exception as e:
            messagebox.showerror('错误', f'读取文件失败: {e}')
            return

        # expand course-level
        try:
            expanded = expand_course_attendance(df)
        except Exception as e:
            messagebox.showerror('错误', f'解析失败: {e}')
            return

        threshold = int(self.threshold.get())
        hours_per = float(self.hours_per_session.get())
        try:
            generate_report_excel(expanded, outp, threshold_sessions=threshold, hours_per_session=hours_per)
        except Exception as e:
            messagebox.showerror('错误', f'导出失败: {e}')
            return

        messagebox.showinfo('完成', f'分析完成，结果已导出到\n{outp}')


def main():
    root = tk.Tk()
    app = AttendanceUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
