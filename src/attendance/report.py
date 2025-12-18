import pandas as pd
from typing import Optional


def export_offenders_to_excel(df: pd.DataFrame, out_path: str, hours_per_session: float = 2.0) -> None:
    """将超限学生表导出为 Excel 文件（含简单样式）。"""
    if df.empty:
        # 仍然创建一个空表以示意
        pd.DataFrame(columns=["student_id", "name", "class", "total_absent_hours", "absent_dates"]).to_excel(out_path, index=False)
        return

    # 使用 xlsxwriter 以便将来扩展样式
    with pd.ExcelWriter(out_path, engine="xlsxwriter") as writer:
        # 以节（sessions）为单位显示为整数
        d = df.copy()
        d["sessions"] = (d["total_absent_hours"] / hours_per_session).astype(int)
        # 重排列，先 student info，再 sessions，再 hours 和日期
        cols = [c for c in d.columns if c not in ("sessions",)]
        cols = cols[:3] + ["sessions"] + [c for c in cols[3:] if c not in ("sessions",)]
        d.to_excel(writer, sheet_name="offenders", index=False, columns=cols)
        workbook = writer.book
        worksheet = writer.sheets["offenders"]
        # 调整列宽
        for i, col in enumerate(d.columns):
            max_len = max(d[col].astype(str).map(len).max(), len(col)) + 2
            worksheet.set_column(i, i, max_len)


def generate_course_report(expanded_df: pd.DataFrame, out_path: str, threshold_sessions: int = 10, hours_per_session: float = 2.0) -> None:
    """
    为单门课程（或多门课程的 DataFrame）生成要求的文本式报表布局：

    结构示例：
    课程名称: 工业互联网基础
    旷课
    学生名1    旷课日期1, 旷课日期2, ...
    学生名2    ...
    请假
    学生名3    请假日期1, ...
    缺勤
    学生名4    缺勤日期1, ...

    只列出超过 `threshold_sessions` 的学生（按节数计算）。
    """
    import xlsxwriter
    from pathlib import Path

    outp = Path(out_path)
    outp.parent.mkdir(parents=True, exist_ok=True)

    # ensure date column is datetime-like
    if 'date' in expanded_df.columns:
        expanded_df['date'] = pd.to_datetime(expanded_df['date'])

    workbook = xlsxwriter.Workbook(str(outp))
    worksheet = workbook.add_worksheet('分析结果')
    bold = workbook.add_format({'bold': True})

    row = 0

    # group by course/class (字段名为 'class')
    for course, g in expanded_df.groupby('class'):
        # 课程名称行
        worksheet.write(row, 0, f'课程名称: {course}', bold)
        row += 1

        def write_section(title, statuses):
            nonlocal row
            worksheet.write(row, 0, title, bold)
            row += 1

            subset = g[g['status'].isin(statuses)].copy()
            if subset.empty:
                worksheet.write(row, 0, '无')
                row += 1
                return

            agg = subset.groupby('name').agg(total_hours=('hours', 'sum'), dates=('date', lambda x: ','.join(sorted({pd.to_datetime(d).strftime('%Y-%m-%d') for d in x}))))
            agg = agg.reset_index()
            # 每次记录已用 hours 表示课时数；题主说明 1次=2课时=2节
            # 计算缺勤次数（occurrences） = total_hours / hours_per_occurrence
            hours_per_occurrence = hours_per_session  # each occurrence represents this many hours
            agg['occurrences'] = (agg['total_hours'] / hours_per_occurrence).astype(int)
            # 节数（sessions）直接等于课时数（integer）
            agg['sessions'] = agg['total_hours'].astype(int)
            # 按缺勤次数进行筛选；threshold_sessions 表示节数阈值，转换为次数阈值再比较
            threshold_occurrences = threshold_sessions / hours_per_occurrence
            # 包含等于阈值的学生（>=），以满足“10 节等同于 5 次并应当被列为超阈值”的要求
            offenders = agg[agg['occurrences'] >= threshold_occurrences]
            if offenders.empty:
                worksheet.write(row, 0, '无超过阈值的学生')
                row += 1
                return

            # 将缺勤日期拆成多列：先复制 offenders 防止 SettingWithCopyWarning
            offenders = offenders.copy()
            offenders.loc[:, 'date_list'] = offenders['dates'].apply(lambda s: [x.strip() for x in str(s).split(',') if x.strip()])
            max_dates = offenders['date_list'].map(len).max()

            # 写入表头（中文），日期列按最大列数展开
            # 使用动态表头，明确表示这是本节标题下的次数与节数，并显示是否超阈值
            worksheet.write(row, 0, '学生姓名', bold)
            worksheet.write(row, 1, f'{title}次数', bold)
            worksheet.write(row, 2, f'{title}节数', bold)
            worksheet.write(row, 3, '是否超阈值', bold)
            for i in range(max_dates):
                worksheet.write(row, 4 + i, f'缺勤日期{i+1}', bold)
            row += 1

            # 对于可见性：先列出所有有非零记录的学生，并在一列中标注是否超阈值
            agg = agg.sort_values(['occurrences', 'sessions'], ascending=False)
            for _, r in agg.iterrows():
                # 只显示有记录（sessions>0）的学生
                if int(r['sessions']) <= 0:
                    continue
                worksheet.write(row, 0, r['name'])
                worksheet.write(row, 1, int(r['occurrences']))
                worksheet.write(row, 2, int(r['sessions']))
                worksheet.write(row, 3, '是' if r['occurrences'] >= threshold_occurrences else '否')
                dates = r.get('date_list', [])
                for i, dval in enumerate(dates):
                    worksheet.write(row, 4 + i, dval)
                row += 1

        write_section('旷课', ['旷课'])
        write_section('请假', ['请假'])
        write_section('缺勤', ['旷课', '请假'])

        # 空行间隔
        row += 1

    workbook.close()

    # 附加一个按学生的汇总表（每人三列：旷课(节)、请假(节)、缺勤(节)），方便快速核对
    try:
        import pandas as _pd
        summary_path = outp
        # 使用 openpyxl 读回并在同一文件中添加汇总表
        from openpyxl import load_workbook
        wb = load_workbook(str(summary_path))
        if '汇总' in wb.sheetnames:
            del wb['汇总']
        ws = wb.create_sheet('汇总')
        # 计算汇总
        df_all = expanded_df.copy()
        agg_旷 = df_all[df_all['status'] == '旷课'].groupby('name')['hours'].sum()
        agg_请 = df_all[df_all['status'] == '请假'].groupby('name')['hours'].sum()
        agg_all = df_all[df_all['status'].isin(['旷课', '请假'])].groupby('name')['hours'].sum()
        names = sorted(set(agg_旷.index) | set(agg_请.index) | set(agg_all.index))
        # 写表头
        ws.append(['学生姓名', '旷课(节)', '请假(节)', '缺勤(节)'])
        for n in names:
            ws.append([n, int(agg_旷.get(n, 0)), int(agg_请.get(n, 0)), int(agg_all.get(n, 0))])
        wb.save(str(summary_path))
    except Exception:
        # 不要让汇总的失败阻断主流程；在需要时可以打印日志
        pass
