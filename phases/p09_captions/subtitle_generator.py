# phases/p09_captions/subtitle_generator.py

import whisper, json, subprocess
from pathlib import Path

class SubtitleGenerator:
    def __init__(self):
        # Load Whisper model (runs locally, free)
        self.model = whisper.load_model("base")  # or "small" for better accuracy
        self.output_dir = Path("data/captions")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def transcribe_with_timestamps(self, audio_path):
        """Get word-level timestamps using Whisper."""
        result = self.model.transcribe(
            audio_path,
            word_timestamps=True,
            language="en"
        )
        
        words = []
        for segment in result["segments"]:
            for word_data in segment.get("words", []):
                words.append({
                    "word": word_data["word"].strip(),
                    "start": word_data["start"],
                    "end": word_data["end"]
                })
        return words

    def words_to_srt(self, words, output_path, words_per_caption=3):
        """Group words into caption blocks."""
        captions = []
        for i in range(0, len(words), words_per_caption):
            group = words[i:i+words_per_caption]
            if not group:
                continue
            start = group[0]["start"]
            end = group[-1]["end"]
            text = " ".join(w["word"] for w in group).upper()
            captions.append((start, end, text))

        with open(output_path, "w") as f:
            for idx, (start, end, text) in enumerate(captions, 1):
                f.write(f"{idx}\n")
                f.write(f"{self._fmt_time(start)} --> {self._fmt_time(end)}\n")
                f.write(f"{text}\n\n")

        return output_path

    def burn_captions_ffmpeg(self, video_path, srt_path, output_path):
        """Burn subtitles into video with YouTube Shorts style."""
        subtitle_style = (
            "FontName=Arial Black,"
            "FontSize=18,"
            "PrimaryColour=&H00FFFFFF,"  # white
            "OutlineColour=&H00000000,"  # black outline
            "BorderStyle=3,"
            "Outline=3,"
            "Shadow=0,"
            "Alignment=2,"  # center bottom
            "MarginV=400"   # push up from bottom
        )
        cmd = [
            "ffmpeg", "-i", str(video_path),
            "-vf", f"subtitles={srt_path}:force_style='{subtitle_style}'",
            "-c:a", "copy",
            str(output_path), "-y"
        ]
        subprocess.run(cmd, check=True)
        return output_path

    def _fmt_time(self, seconds):
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"