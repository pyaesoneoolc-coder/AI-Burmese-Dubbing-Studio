# AI Burmese Dubbing Studio

A Windows-friendly, open-source starter project for creating Burmese-dubbed videos with **hard-burned Burmese subtitles**.

## Planned pipeline

1. Import a local video (YouTube URL support will be added in a later milestone).
2. Transcribe English or Chinese speech with timestamps.
3. Detect speakers and translate dialogue into Burmese.
4. Generate Burmese voice tracks and synchronize them to the original timing.
5. Preserve or replace background music, mix sound effects, and export.
6. Burn Burmese subtitles permanently into the MP4 video.

## Current milestone

The first version provides a Streamlit interface for importing a video, pasting/editing SRT subtitles, and burning those subtitles into an MP4 with FFmpeg. Speech recognition, diarization, translation, TTS, and music separation are planned modules and are not implemented yet.

## Requirements

- Windows 11
- Python 3.11
- FFmpeg installed and available on PATH
- A Myanmar Unicode font (for example, Myanmar Text or Noto Sans Myanmar)

## Setup (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app/main.py
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## FFmpeg

Install FFmpeg and make sure `ffmpeg` works in a new terminal:

```powershell
ffmpeg -version
```

## Subtitle workflow

- Paste SRT-formatted Burmese subtitles into the editor.
- Choose a font name available on your computer.
- Click **Burn hard subtitles**.
- Download the resulting MP4. The subtitle text is permanently rendered into the video.

## Project structure

```
app/
  main.py
  core/
    media.py
    subtitles.py
requirements.txt
```

## Privacy

Do not upload private videos or confidential material to a public repository. The app processes local uploads on the computer running Streamlit; generated media is stored in a temporary working directory during the session.
