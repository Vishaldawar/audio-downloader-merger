# Audio Downloader & Merger

A Streamlit app that downloads audio from YouTube videos, trims each clip to a start and end timestamp, merges the clips into a single MP3, and lets you download the result.

Built with [yt-dlp](https://github.com/yt-dlp/yt-dlp), [pydub](https://github.com/jiaaro/pydub) and [Streamlit](https://streamlit.io).

## Features

- Add any number of clips, each with its own YouTube URL, start time and end time
- Reorder or remove clips before merging
- Leave the end time blank to go to the end of the video
- Optional crossfade between clips (0 to 3000 ms)
- Preview the merged audio in the browser and download it as an MP3
- Downloads are cached per URL, so tweaking timestamps doesn't re-download the video

## Requirements

- Python 3.10 or newer
- [ffmpeg](https://ffmpeg.org/) (`brew install ffmpeg` on macOS)
- [Deno](https://deno.com/) (recommended by yt-dlp for YouTube): `brew install deno`

## Setup

```bash
git clone https://github.com/Vishaldawar/audio-downloader-merger.git
cd audio-downloader-merger

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
streamlit run app_merger.py
```

Then open the URL Streamlit prints (usually http://localhost:8501).

1. Paste a YouTube URL into **Clip 1** and set the start and end times.
2. Click **Add another clip** for each additional clip. Use the arrows to reorder.
3. Optionally set a crossfade.
4. Click **Merge clips**, then **Download merged MP3**.

### Timestamp formats

| Input        | Meaning              |
|--------------|----------------------|
| `90`         | 90 seconds           |
| `1:30`       | 1 minute 30 seconds  |
| `01:02:03`   | 1 hour 2 min 3 sec   |

### Crossfade

The crossfade overlaps the end of one clip with the start of the next. A value of `0` is a hard cut, `200-500 ms` softens the join, and `1000+ ms` gives a music-style blend. Each join shortens the total length by the crossfade amount.

## Project structure

```
.
├── app_merger.py      # Streamlit app: download, trim, merge
├── requirements.txt
├── README.md
└── .gitignore
```

## Troubleshooting

**"The page needs to be reloaded" or other YouTube extraction errors**
YouTube changes frequently. Update yt-dlp and make sure you are on Python 3.10+:

```bash
pip install -U "yt-dlp[default]"
```

**`ffmpeg` / `ffprobe` not found**
Install ffmpeg and make sure it is on your `PATH` (`ffmpeg -version` should work).

**"Sign in to confirm you're not a bot"**
Pass your browser cookies to yt-dlp (for example `"cookiesfrombrowser": ("chrome",)` in the yt-dlp options). Never commit cookie files.

**A playlist URL downloads far too much**
The app sets `noplaylist`, so only the single video in the link is downloaded.

## Limitations

- Everything is processed in memory, so merging many long videos uses a lot of RAM.
- The full video audio is downloaded before trimming.
- There is no volume matching between clips from different videos.

## Disclaimer

For personal use only. Only download content you have the right to use. Downloading from YouTube may violate its Terms of Service for some videos.