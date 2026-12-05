import yt_dlp

def download_mp3(youtube_url, output_folder="./downloaded_content"):
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": f"{output_folder}/%(title)s.%(ext)s",
        "noplaylist": True,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([youtube_url])
    print("Audio Downloaded!")

if __name__ == "__main__":
    download_mp3("https://www.youtube.com/watch?v=c-qVSwa67B4")