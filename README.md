# AutoExcel

轻量级 Excel 自动化项目骨架。

## 快速开始（Windows PowerShell）

```powershell
Set-Location -Path 'C:\Users\Mia\Documents\AutoExcel'
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\main.py
```

- 虚拟环境位于 `.venv/`，请将其加入 `.gitignore`。
- 若 PowerShell 阻止脚本运行，使用 `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process` 临时允许当前会话。
