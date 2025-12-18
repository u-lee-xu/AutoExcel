import pandas as pd


def read_excel(path: str) -> pd.DataFrame:
    """读取 Excel 文件并返回 DataFrame。使用 openpyxl 引擎。

    期望文件包含至少以下列（不区分大小写）：
    - student_id
    - name
    - class
    - date
    - status
    - hours (可选)
    """
    df = pd.read_excel(path, engine="openpyxl")
    # 统一列名小写
    df.columns = [c.lower() for c in df.columns]
    return df
