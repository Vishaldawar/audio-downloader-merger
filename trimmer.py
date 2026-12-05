from pydub import AudioSegment

# 1. Load your MP3 file
file = "Twist ｜ Groom Squad #zoegotnitted  #twist #wedding #trending #youtube.mp3"
audio = AudioSegment.from_mp3(f"./downloaded_content/{file}")

# 2. Define start and end times in milliseconds
start_time = 10 * 1000  # 10 seconds
end_time = 30 * 1000    # 30 seconds

# 3. Slice the audio
trimmed_audio = audio[start_time:end_time]

# 4. Export the result
trimmed_audio.export(f"./trimmed_content/trimmed_output_{file}", format="mp3")
