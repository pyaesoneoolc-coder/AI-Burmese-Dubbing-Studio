from __future__ import annotations
from pathlib import Path
import streamlit as st
from app.core.engine import (build_dub_track, diarize_segments, download_youtube, export_video,
    extract_audio, get_duration, separate_music, transcribe, translate_segments, write_segments_srt)

st.set_page_config(page_title="AI Burmese Dubbing Studio", page_icon="🎙️", layout="wide")
st.title("🎙️ AI Burmese Dubbing Studio")
st.caption("Local-first video transcription, Burmese translation, dubbing and hard subtitles")
st.info("Burmese TTS uses Nara Mini v1 (Apache 2.0). Chinese-to-Burmese translation uses NLLB (CC-BY-NC 4.0); do not use that translation model for commercial work. English-to-Burmese uses a separate Apache-licensed model.")
work = Path("work").resolve()
for name in ("audio", "voices", "exports", "separation"):
    (work / name).mkdir(parents=True, exist_ok=True)
for key, default in (("segments", []), ("video_path", ""), ("audio_path", ""), ("music_path", ""), ("dub_path", "")):
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("Settings")
    asr_model = st.selectbox("Speech recognition model", ["tiny", "base", "small", "medium"], index=2)
    language = st.selectbox("Source language", ["auto", "en", "zh"], index=0)
    voice = st.selectbox("Burmese voice", ["shoon", "thazin", "ko_banyar", "htet_myat"], index=0)
    font_name = st.text_input("Myanmar font", "Myanmar Text")
    font_size = st.slider("Subtitle size", 18, 44, 26)
    use_music = st.checkbox("Try to preserve instrumental music (Demucs)", value=False)
    music_volume = st.slider("Background music level", 0.0, 0.8, 0.22, 0.02)
    hf_token = st.text_input("Hugging Face token (optional; speaker detection)", type="password")

st.subheader("1. Load a video")
tab_upload, tab_url = st.tabs(["Upload video", "YouTube URL"])
with tab_upload:
    upload = st.file_uploader("Video file", type=["mp4", "mov", "mkv", "avi", "webm"])
    if upload and st.button("Save uploaded video"):
        path = work / Path(upload.name).name
        path.write_bytes(upload.getbuffer())
        st.session_state.video_path = str(path)
        st.success(f"Loaded {path.name}")
with tab_url:
    url = st.text_input("Video URL")
    if st.button("Download video URL"):
        try:
            with st.spinner("Downloading video..."):
                path = download_youtube(url.strip(), work)
            st.session_state.video_path = str(path)
            st.success(f"Downloaded {path.name}")
        except Exception as exc:
            st.error(f"Download failed: {exc}")

video = Path(st.session_state.video_path) if st.session_state.video_path else None
if video and video.exists():
    st.video(str(video))
    st.caption(f"Duration: {get_duration(video):.1f} seconds")

st.subheader("2. Transcribe speech")
if st.button("Start transcription", type="primary", disabled=not (video and video.exists())):
    try:
        audio = extract_audio(video, work / "audio" / "source.wav")
        st.session_state.audio_path = str(audio)
        with st.spinner("Transcribing locally. First run downloads the model..."):
            st.session_state.segments = transcribe(audio, asr_model, language)
        st.success(f"Transcribed {len(st.session_state.segments)} segments.")
    except Exception as exc:
        st.error(f"Transcription failed: {exc}")

if st.session_state.segments:
    st.subheader("3. Review transcript and translate")
    edited = st.data_editor(st.session_state.segments, num_rows="dynamic", use_container_width=True,
        column_config={"start": st.column_config.NumberColumn("Start (s)", format="%.2f"),
                       "end": st.column_config.NumberColumn("End (s)", format="%.2f")})
    st.session_state.segments = edited
    if st.button("Translate into Burmese"):
        try:
            with st.spinner("Loading translation model and translating..."):
                st.session_state.segments = translate_segments(st.session_state.segments, language if language != "auto" else "en")
            st.success("Translation complete. Review every line.")
        except Exception as exc:
            st.error(f"Translation failed: {exc}")

if st.session_state.segments:
    st.subheader("4. Optional speaker detection")
    st.caption("Requires Hugging Face account, accepted pyannote terms and a read token.")
    if st.button("Detect speakers", disabled=not bool(st.session_state.audio_path)):
        try:
            with st.spinner("Detecting speakers..."):
                st.session_state.segments = diarize_segments(Path(st.session_state.audio_path),
                    st.session_state.segments, hf_token)
            st.success("Speaker labels assigned.")
        except Exception as exc:
            st.error(f"Speaker detection unavailable: {exc}")

    st.subheader("5. Generate Burmese voice")
    st.caption("Choose one of four preset Burmese voices. Speaker-specific automatic voice assignment is not included yet.")
    if st.button("Generate Burmese voice track"):
        if not all((s.get("translation") or "").strip() for s in st.session_state.segments):
            st.error("Translate the transcript first.")
        else:
            try:
                with st.spinner("Generating Burmese speech. First run downloads the TTS model..."):
                    dub = build_dub_track(st.session_state.segments, work / "exports" / "burmese_dub.wav",
                        get_duration(video), work / "voices", voice)
                st.session_state.dub_path = str(dub)
                st.audio(str(dub))
                st.success("Burmese voice track generated.")
            except Exception as exc:
                st.error(f"TTS failed: {exc}")

    st.subheader("6. Optional background music separation")
    if use_music and st.session_state.audio_path and st.button("Separate vocals from music"):
        try:
            with st.spinner("Demucs separating accompaniment..."):
                bed = separate_music(Path(st.session_state.audio_path), work / "separation")
            if bed:
                st.session_state.music_path = str(bed)
                st.audio(str(bed))
                st.success("Instrumental accompaniment ready.")
            else:
                st.error("Demucs failed. Install requirements-optional.txt first.")
        except Exception as exc:
            st.error(f"Separation failed: {exc}")

    st.subheader("7. Export final MP4 with hard subtitles")
    if st.button("Render final Burmese MP4", type="primary"):
        dub = Path(st.session_state.dub_path) if st.session_state.dub_path else None
        if not dub or not dub.exists():
            st.error("Generate the Burmese voice track first.")
        else:
            try:
                srt = write_segments_srt(st.session_state.segments, work / "exports" / "burmese_subtitles.srt")
                bed = Path(st.session_state.music_path) if st.session_state.music_path else None
                output = work / "exports" / f"{video.stem}_burmese_dubbed_hardsub.mp4"
                with st.spinner("Rendering video, Burmese audio and permanent subtitles..."):
                    export_video(video, dub, srt, output, bed, font_name, font_size, music_volume)
                st.success("Final video rendered.")
                st.video(str(output))
                st.download_button("Download final MP4", output.read_bytes(), file_name=output.name, mime="video/mp4")
                st.download_button("Download Burmese SRT", srt.read_bytes(), file_name=srt.name, mime="application/x-subrip")
            except Exception as exc:
                st.error(f"Export failed: {exc}")

with st.expander("Known limitations"):
    st.markdown("""
    - CPU inference can be slow; first use downloads several model files.
    - Speaker detection is optional and gated by Hugging Face model terms.
    - Demucs is optional and must be installed separately.
    - One Burmese synthetic voice is used for all speakers in this starter.
    - Speech recognition and translation can be wrong; review every line.
    - The voice is fitted into the original speech slot; long lines may sound fast.
    """)
