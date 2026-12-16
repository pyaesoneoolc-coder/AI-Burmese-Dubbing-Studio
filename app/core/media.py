"""Basic media helpers."""
from pathlib import Path
import shutil

def find_ffmpeg() -> str | None:
    return shutil.which("ffmpeg")

def ensure_workdir() -> Path:
    path = Path("work").resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path
