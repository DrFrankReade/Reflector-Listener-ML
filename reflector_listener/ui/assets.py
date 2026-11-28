from pathlib import Path
import sys
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2]

def asset_path(name: str) -> Path:
    path = APP_DIR / "assets" / name
    if not path.is_file() and getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "assets" / name
    return path
