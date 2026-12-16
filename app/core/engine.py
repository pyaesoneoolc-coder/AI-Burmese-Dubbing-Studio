"""Local AI media pipeline. Heavy models are loaded only when requested."""
from __future__ import annotations
import os
import subprocess
from pathlib import Path
from typing import Any
import numpy as np
import soundfile as sf
from scipy.signal import resample

TRANSLATION_MODEL = os.getenv("TRANSLATION_MODEL", "Ko-Yin-Maung/mig-mt-2.5b-eng-mya")
TTS_REPO = os.getenv("TTS_REPO", "YeeNyunn/nara-mini-v1")

def run_cmd(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError((result.stderr or "Command failed")[-5000:])

def download_youtube(url: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(["yt-dlp", "--no-playlist", "-f", "bv*+ba/b", "--merge-output-format", "mp4",
             "-o", str(output_dir / "youtube_source.%(ext)s"), url])
    candidates = sorted(output_dir.glob("youtube_source.*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise RuntimeError("YouTube download did not produce a video file.")
    return candidates[0]

def extract_audio(video: Path, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    run_cmd(["ffmpeg", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
             "-c:a", "pcm_s16le", str(destination)])
    return destination

def transcribe(audio_path: Path, model_size: str = "small", language: str = "auto") -> list[dict[str, Any]]:
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    lang = None if language == "auto" else language
    segments, _info = model.transcribe(str(audio_path), language=lang, vad_filter=True, beam_size=5)
    return [{"start": float(s.start), "end": float(s.end), "text": (s.text or "").strip(),
             "speaker": "SPEAKER_00", "translation": ""} for s in segments if (s.text or "").strip()]

def translate_segments(segments: list[dict[str, Any]], source_language: str = "en") -> list[dict[str, Any]]:
    import torch
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    if source_language == "zh":
        # NLLB supports Chinese -> Burmese, but its model card is CC-BY-NC 4.0.
        model_id = "facebook/nllb-200-distilled-600M"
        tokenizer = AutoTokenizer.from_pretrained(model_id, src_lang="zho_Hans")
        model = AutoModelForSeq2SeqLM.from_pretrained(model_id)
        target_id = tokenizer.convert_tokens_to_ids("mya_Mymr")
    else:
        model_id = TRANSLATION_MODEL
        tokenizer = AutoTokenizer.from_pretrained(model_id)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_id)
        target_id = None
    model.eval()
    for item in segments:
        text = item["text"].strip()
        if text:
            inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
            with torch.no_grad():
                kwargs = {"max_new_tokens": 160, "num_beams": 4}
                if target_id is not None:
                    kwargs["forced_bos_token_id"] = target_id
                tokens = model.generate(**inputs, **kwargs)
            item["translation"] = tokenizer.decode(tokens[0], skip_special_tokens=True).strip()
    return segments

def diarize_segments(audio_path: Path, segments: list[dict[str, Any]], hf_token: str) -> list[dict[str, Any]]:
    if not hf_token.strip():
        raise ValueError("Speaker detection needs a Hugging Face read token and accepted pyannote model terms.")
    import torch
    from pyannote.audio import Pipeline
    pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-community-1", token=hf_token.strip())
    if torch.cuda.is_available():
        pipeline.to(torch.device("cuda"))
    diarization = pipeline(str(audio_path))
    turns = [(float(t.start), float(t.end), str(spk))
             for t, _track, spk in diarization.itertracks(yield_label=True)]
    for seg in segments:
        mid = (seg["start"] + seg["end"]) / 2
        seg["speaker"] = next((spk for a, b, spk in turns if a <= mid <= b), "SPEAKER_00")
    return segments

def separate_music(audio_path: Path, output_dir: Path) -> Path | None:
    prepared = output_dir / f"{audio_path.stem}_stereo_44100.wav"
    prepared.parent.mkdir(parents=True, exist_ok=True)
    try:
        run_cmd(["ffmpeg", "-y", "-i", str(audio_path), "-ac", "2", "-ar", "44100",
                 "-c:a", "pcm_s16le", str(prepared)])
        run_cmd(["python", "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs",
                 "-o", str(output_dir), str(prepared)])
    except Exception:
        return None
    stem = output_dir / "htdemucs" / prepared.stem / "no_vocals.wav"
    return stem if stem.exists() else None

def synthesize_burmese(text: str, destination: Path, voice: str = "shoon") -> Path:
    from huggingface_hub import snapshot_download
    import sys
    destination.parent.mkdir(parents=True, exist_ok=True)
    model_dir = Path(snapshot_download(
        repo_id=TTS_REPO,
        allow_patterns=["frontend/**", f"onnx/{voice}/**", "config.json", "synthesize.py", "requirements.txt"]
    ))
    requirements_file = model_dir / "requirements.txt"
    stamp = Path.home() / ".ai_burmese_dubbing" / "nara_deps_installed"
    if requirements_file.exists() and not stamp.exists():
        run_cmd([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)])
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text("installed", encoding="utf-8")
    script = model_dir / "synthesize.py"
    if not script.exists():
        raise RuntimeError(f"Nara Mini synthesize.py not found in model folder: {model_dir}")
    run_cmd([sys.executable, str(script), "--voice", voice, "--text", text, "--output", str(destination)])
    if not destination.exists():
        raise RuntimeError("Nara Mini did not create the requested WAV file.")
    return destination

def _fit_audio(samples: np.ndarray, target_samples: int) -> np.ndarray:
    if target_samples <= 0:
        return np.zeros(0, dtype=np.float32)
    if len(samples) > target_samples:
        samples = resample(samples, target_samples).astype(np.float32)
    if len(samples) < target_samples:
        samples = np.pad(samples, (0, target_samples - len(samples)))
    return samples[:target_samples].astype(np.float32)

def build_dub_track(segments: list[dict[str, Any]], output: Path, duration: float, voice_dir: Path, voice: str = "shoon") -> Path:
    sample_rate = 22050
    total = int(duration * sample_rate)
    mix = np.zeros(total, dtype=np.float32)
    voice_dir.mkdir(parents=True, exist_ok=True)
    for index, seg in enumerate(segments):
        text = (seg.get("translation") or "").strip()
        if not text:
            continue
        wav = synthesize_burmese(text, voice_dir / f"line_{index:04d}.wav", voice)
        data, sr = sf.read(wav, dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sr != sample_rate:
            data = resample(data, int(len(data) * sample_rate / sr)).astype(np.float32)
        start = max(0, int(float(seg["start"]) * sample_rate))
        end = min(total, int(float(seg["end"]) * sample_rate))
        fitted = _fit_audio(data, max(0, end - start))
        if len(fitted):
            mix[start:start + len(fitted)] += fitted * 0.92
    peak = float(np.max(np.abs(mix))) if len(mix) else 0.0
    if peak > 0.98:
        mix *= 0.98 / peak
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output, mix, sample_rate)
    return output

def get_duration(media: Path) -> float:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "default=noprint_wrappers=1:nokey=1", str(media)],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("Could not read media duration. Check FFmpeg installation.")
    return float(result.stdout.strip())

def format_srt_time(seconds: float) -> str:
    millis = max(0, int(round(seconds * 1000)))
    hours, millis = divmod(millis, 3600000)
    minutes, millis = divmod(millis, 60000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

def write_segments_srt(segments: list[dict[str, Any]], path: Path) -> Path:
    lines = []
    for i, seg in enumerate(segments, 1):
        text = (seg.get("translation") or "").strip()
        if text:
            lines.extend([str(i), f"{format_srt_time(seg['start'])} --> {format_srt_time(seg['end'])}", text, ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8-sig")
    return path

def export_video(video: Path, dub_audio: Path, subtitle_file: Path, output: Path,
                 music_bed: Path | None = None, font_name: str = "Myanmar Text",
                 font_size: int = 26, music_volume: float = 0.22) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    inputs = ["-i", str(video), "-i", str(dub_audio)]
    if music_bed and music_bed.exists():
        inputs += ["-i", str(music_bed)]
        af = f"[1:a]volume=1.0[dub];[2:a]volume={music_volume}[bed];[dub][bed]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    else:
        af = "[1:a]anull[aout]"
    srt = subtitle_file.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    vf = f"subtitles='{srt}':force_style='FontName={font_name},FontSize={font_size},Outline=2,Shadow=1,Alignment=2,MarginV=34'"
    run_cmd(["ffmpeg", "-y", *inputs, "-filter_complex", af, "-map", "0:v:0", "-map", "[aout]",
             "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(output)])
    return output
