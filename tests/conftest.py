import sys
from pathlib import Path

# Ensure project's src/ is on sys.path so imports like `attendance` work during tests
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
