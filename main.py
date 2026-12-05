import io
import tempfile
from pathlib import Path

import streamlit as st
import yt_dlp
from pydub import AudioSegment

st.set_page_config(page_title="YouTube Audio Merger", page_icon="🎧")


# ---------------- helpers ----------------
def parse_timestamp(text: str) -> float:
    """Accepts '90', '1:30', or '01:02:03' (decimals ok) and returns seconds."""
    text = text.strip()
    if not text:
        raise ValueError("empty timestamp")
    parts = text.split(":")
    if len(parts) > 3:
        raise ValueError(f"invalid timestamp {text!r}")
    seconds = 0.0
    for part in parts:
        seconds = seconds * 60 + float(part)
    if seconds < 0:
        raise ValueError("timestamp can't be negative")
    return seconds


def fmt(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


@st.cache_data(show_spinner=False, max_entries=20)
def download_audio(url: str) -> tuple[bytes, str]:
    """Download a video's audio as MP3. Returns (mp3_bytes, title)."""
    with tempfile.TemporaryDirectory() as tmp:
        opts = {
            "format": "bestaudio/best",
            "outtmpl": f"{tmp}/%(id)s.%(ext)s",
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
        mp3_path = Path(tmp) / f"{info['id']}.mp3"
        return mp3_path.read_bytes(), info.get("title", "audio")


# ---------------- clip list state ----------------
if "clip_ids" not in st.session_state:
    st.session_state.clip_ids = [0]
    st.session_state.next_id = 1


def add_clip():
    st.session_state.clip_ids.append(st.session_state.next_id)
    st.session_state.next_id += 1


def remove_clip(cid: int):
    st.session_state.clip_ids.remove(cid)


def move_clip(cid: int, delta: int):
    ids = st.session_state.clip_ids
    i = ids.index(cid)
    j = i + delta
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]


# ---------------- UI ----------------
st.title("🎧 YouTube Audio Merger")
st.caption("Add one or more clips, set a start and end for each, and download them merged into one MP3.")

for n, cid in enumerate(st.session_state.clip_ids, start=1):
    with st.container(border=True):
        top = st.columns([6, 1, 1, 1])
        top[0].markdown(f"**Clip {n}**")
        top[1].button("↑", key=f"up_{cid}", on_click=move_clip, args=(cid, -1),
                      disabled=n == 1, help="Move up")
        top[2].button("↓", key=f"down_{cid}", on_click=move_clip, args=(cid, 1),
                      disabled=n == len(st.session_state.clip_ids), help="Move down")
        top[3].button("🗑", key=f"del_{cid}", on_click=remove_clip, args=(cid,),
                      disabled=len(st.session_state.clip_ids) == 1, help="Remove clip")

        st.text_input("YouTube URL", key=f"url_{cid}",
                      placeholder="https://www.youtube.com/watch?v=...")
        c1, c2 = st.columns(2)
        c1.text_input("Start", value="0:00", key=f"start_{cid}",
                      help="Formats: 90, 1:30, 01:02:03")
        c2.text_input("End", value="0:30", key=f"end_{cid}",
                      help="Leave blank to go to the end of the video")

st.button("➕ Add another clip", on_click=add_clip)

crossfade_ms = st.slider("Crossfade between clips (ms)", 0, 3000, 0, step=100,
                         help="0 = hard cut. Overlaps the end of one clip with the start of the next.")

if st.button("Merge clips", type="primary"):
    st.session_state.pop("result", None)

    # 1. Validate every clip before doing any work
    clips, errors = [], []
    for n, cid in enumerate(st.session_state.clip_ids, start=1):
        url = st.session_state.get(f"url_{cid}", "").strip()
        if not url:
            errors.append(f"Clip {n}: URL is missing.")
            continue
        try:
            start_s = parse_timestamp(st.session_state.get(f"start_{cid}", "0"))
            end_text = st.session_state.get(f"end_{cid}", "").strip()
            end_s = parse_timestamp(end_text) if end_text else None
        except ValueError as e:
            errors.append(f"Clip {n}: {e}.")
            continue
        if end_s is not None and end_s <= start_s:
            errors.append(f"Clip {n}: end time must be after start time.")
            continue
        clips.append((n, url, start_s, end_s))

    if errors:
        for e in errors:
            st.error(e)
        st.stop()

    # 2. Download + trim each clip
    segments, summary = [], []
    progress = st.progress(0.0, text="Starting...")
    for i, (n, url, start_s, end_s) in enumerate(clips):
        progress.progress(i / len(clips), text=f"Clip {n}/{len(clips)}: downloading...")
        try:
            mp3_bytes, title = download_audio(url)
        except Exception as e:
            progress.empty()
            st.error(f"Clip {n}: download failed: {e}")
            st.stop()

        audio = AudioSegment.from_file(io.BytesIO(mp3_bytes), format="mp3")
        duration_s = len(audio) / 1000
        if start_s >= duration_s:
            progress.empty()
            st.error(f"Clip {n}: start time is beyond the end of the video ({fmt(duration_s)}).")
            st.stop()

        real_end = min(end_s, duration_s) if end_s is not None else duration_s
        if end_s is not None and end_s > duration_s:
            st.warning(f"Clip {n}: end time exceeds video length; clamped to {fmt(duration_s)}.")

        segments.append(audio[int(start_s * 1000):int(real_end * 1000)])
        summary.append(f"{n}. {title} ({fmt(start_s)} to {fmt(real_end)})")

    # 3. Merge
    progress.progress(1.0, text="Merging...")
    merged = segments[0]
    for seg in segments[1:]:
        cf = min(crossfade_ms, len(merged), len(seg))
        merged = merged.append(seg, crossfade=cf)

    out = io.BytesIO()
    merged.export(out, format="mp3", bitrate="192k")
    progress.empty()

    st.session_state["result"] = {
        "bytes": out.getvalue(),
        "summary": summary,
        "duration": len(merged) / 1000,
    }

result = st.session_state.get("result")
if result:
    st.success(f"Merged {len(result['summary'])} clip(s), total length {fmt(result['duration'])}")
    with st.expander("Clips included"):
        for line in result["summary"]:
            st.write(line)
    st.audio(result["bytes"], format="audio/mp3")
    st.download_button(
        "⬇️ Download merged MP3",
        data=result["bytes"],
        file_name="merged_audio.mp3",
        mime="audio/mpeg",
    )