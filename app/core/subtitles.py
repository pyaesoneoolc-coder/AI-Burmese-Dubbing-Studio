"""SRT validation and hard-subtitle rendering."""
from pathlib import Path
import re
import subprocess

TIMESTAMP = re.compile(r"^\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}$")

def validate_srt(content: str) -> tuple[bool, str]:
    if not content.strip():
        return False, "Subtitle text is empty."
    blocks = [b for b in re.split(r"\n\s*\n", content.strip()) if b.strip()]
    valid = 0
    for block in blocks:
        lines = block.replace("\r", "").splitlines()
        if len(lines) >= 3 and lines[0].strip().isdigit() and TIMESTAMP.match(lines[1].strip()):
            valid += 1
    return (valid > 0, f"{valid} subtitle cue(s) ready." if valid else "No valid SRT cues found.")

def write_srt(content: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content.strip() + "\n", encoding="utf-8-sig")
    return destination

def _escape_filter_path(path: Path) -> str:
    value = path.resolve().as_posix()
    return value.replace(":", r"\:").replace("'", r"\'")

def burn_srt(video_path: Path, srt_path: Path, output_path: Path,
             font_name: str = "Myanmar Text", font_size: int = 24) -> Path:
    video_path, srt_path = video_path.resolve(), srt_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    vf = (f"subtitles='{_escape_filter_path(srt_path)}':"
          f"force_style='FontName={font_name},FontSize={font_size},"
          "Outline=2,Shadow=1,Alignment=2,MarginV=32'")
    cmd = ["ffmpeg", "-y", "-i", str(video_path), "-vf", vf,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-c:a", "copy", "-movflags", "+faststart", str(output_path.resolve())]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError((result.stderr or "FFmpeg failed")[-4000:])
    return output_path
