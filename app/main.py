from pathlib import Path
import streamlit as st
from app.core.media import ensure_workdir, find_ffmpeg
from app.core.subtitles import burn_srt, validate_srt, write_srt

st.set_page_config(page_title="AI Burmese Dubbing Studio", page_icon="🎙️", layout="wide")
st.title("🎙️ AI Burmese Dubbing Studio")
st.caption("English / Chinese video → Burmese dubbing → hard-burned Burmese subtitles")
st.info("Starter build: local video import and hard-subtitle rendering are available. "
        "Automatic transcription, speaker detection, translation, Burmese TTS, and "
        "background-music separation are planned, not implemented yet.")

ffmpeg = find_ffmpeg()
if ffmpeg:
    st.success(f"FFmpeg detected: {ffmpeg}")
else:
    st.error("FFmpeg not found. Install it, add it to Windows PATH, then restart this app.")

workdir = ensure_workdir()
uploaded = st.file_uploader("1. Choose a video", type=["mp4", "mov", "mkv", "avi", "webm"])
video_path = None
if uploaded:
    video_path = workdir / Path(uploaded.name).name
    video_path.write_bytes(uploaded.getbuffer())
    st.video(str(video_path))

st.header("2. Add Burmese hard subtitles")
default_srt = """1
00:00:01,000 --> 00:00:04,000
မင်္ဂလာပါ။ AI Burmese Dubbing Studio မှ ကြိုဆိုပါတယ်။

2
00:00:04,500 --> 00:00:08,000
ဒီစာတန်းကို သင့်ဇာတ်ကားနဲ့ အစားထိုးနိုင်ပါတယ်။
"""
srt_text = st.text_area("SRT subtitle editor", value=default_srt, height=260)
col1, col2 = st.columns(2)
with col1:
    font_name = st.text_input("Myanmar font name", "Myanmar Text")
with col2:
    font_size = st.slider("Subtitle font size", 16, 48, 24)

if st.button("🔥 Burn hard subtitles", type="primary", use_container_width=True):
    if not ffmpeg:
        st.error("Install FFmpeg first.")
    elif video_path is None:
        st.error("Upload a video first.")
    else:
        valid, message = validate_srt(srt_text)
        if not valid:
            st.error(message)
        else:
            srt_path = write_srt(srt_text, workdir / "burmese_subtitles.srt")
            output = workdir / f"{video_path.stem}_burmese_hardsub.mp4"
            try:
                with st.spinner("Rendering hard subtitles..."):
                    burn_srt(video_path, srt_path, output, font_name, font_size)
                st.success(message)
                st.video(str(output))
                st.download_button("Download subtitled MP4", output.read_bytes(),
                                   file_name=output.name, mime="video/mp4",
                                   use_container_width=True)
            except Exception as exc:
                st.error(f"Rendering failed: {exc}")

with st.expander("Development roadmap"):
    st.markdown("""
    - [x] Local video upload
    - [x] SRT editor
    - [x] Hard subtitles burned into MP4
    - [ ] YouTube URL import
    - [ ] Speech-to-text with timestamps
    - [ ] Automatic speaker diarization
    - [ ] English / Chinese → Burmese translation
    - [ ] Burmese AI voices and speaker-to-voice mapping
    - [ ] Dialogue timing synchronization
    - [ ] Background music separation and SFX mixing
    """)
