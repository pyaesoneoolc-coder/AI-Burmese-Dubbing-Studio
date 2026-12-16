# AI Burmese Dubbing Studio

A local-first Windows app for English/Chinese video transcription, Burmese translation, Burmese voice generation and **hard-burned Burmese subtitles**.

## Implemented pipeline

- Local video upload and optional YouTube URL download (yt-dlp).
- Local speech recognition with faster-whisper and timestamps.
- Editable transcript table.
- English-to-Burmese translation with an Apache-2.0 model.
- Chinese-to-Burmese translation with NLLB-200 (CC-BY-NC 4.0; non-commercial only).
- Burmese text-to-speech using Nara Mini v1 with four preset voices.
- Optional speaker diarization with pyannote (requires Hugging Face account, accepted model terms and read token).
- Optional instrumental separation using Demucs.
- MP4 export with Burmese dub and permanently burned Burmese subtitles.
- SRT export.

## Model licence notes

Nara Mini v1 is Apache 2.0 and permits commercial use subject to its attribution and notice requirements if redistributed. The app downloads only the model assets needed for the selected voice. Chinese-to-Burmese uses NLLB-200, whose model card states CC-BY-NC 4.0; do not use that model for monetized/commercial translation work. The English-to-Burmese model is Ko-Yin-Maung/mig-mt-2.5b-eng-mya (Apache-2.0). Review model cards and upstream notices before redistribution.

## Requirements

- Windows 11
- Python 3.11 (64-bit)
- FFmpeg installed and available on PATH
- Internet connection for first-time model downloads
- Recommended: 32 GB RAM. CPU inference can be slow; NVIDIA GPU acceleration is not configured in this starter setup.

## Install

1. Download or clone this repository to your Windows laptop.
2. Install FFmpeg and add its bin folder to Windows PATH.
3. Double-click install_windows.bat.
4. When installation finishes, double-click run_app.bat.
5. Open the local Streamlit address shown in the terminal (usually http://localhost:8501).

PowerShell alternative: create a Python 3.11 virtual environment, activate it, install requirements.txt, then run streamlit run app/main.py.

Optional features: activate the virtual environment and install requirements-optional.txt. Demucs and pyannote are optional and have additional model download/licensing requirements.

## Workflow

1. Upload a local video or download a video from a URL you are authorized to use.
2. Select the spoken language and run transcription.
3. Correct the transcript and timestamps in the editable table.
4. Translate into Burmese and review the result.
5. Optionally add a Hugging Face read token and run speaker detection.
6. Generate the Burmese voice track and choose a preset voice.
7. Optionally separate accompaniment with Demucs.
8. Render the MP4. Burmese subtitles are permanently burned into the video.

## Known limitations

- This is an early local pipeline, not a finished professional dubbing suite.
- One selected preset voice is used for the whole dub; automatic speaker-to-voice mapping is not implemented yet.
- Speaker detection and Demucs are optional and require separate installation.
- Automatic transcription and translation can make mistakes. Human review is essential.
- The current voice-fit method compresses each generated sentence into its original time slot; long lines may sound fast. Edit the timing or shorten the translation when needed.
- YouTube downloading is subject to YouTube terms, copyright and local law.
- Model weights are downloaded on first use and require disk space.

## Project structure

- app/main.py — Streamlit interface
- app/core/engine.py — transcription, translation, TTS, diarization, separation and export
- app/core/media.py and app/core/subtitles.py — earlier media and subtitle helpers
- install_windows.bat and run_app.bat — Windows setup and launchers

## Privacy

The app processes uploaded files locally. YouTube URLs are fetched by yt-dlp. Model weights are downloaded from their hosting providers. Do not commit source videos, tokens, private keys or personal media to GitHub.
