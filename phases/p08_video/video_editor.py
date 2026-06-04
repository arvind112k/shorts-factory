# phases/p08_video/video_editor.py

from moviepy import VideoClip, AudioFileClip, VideoFileClip, CompositeVideoClip, CompositeAudioClip
import numpy as np
from pathlib import Path
import json

class VideoEditor:
    def __init__(self, config):
        self.w = 1080
        self.h = 1920
        self.fps = 30
        self.output_dir = Path("data/video/final")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def create_background(self, duration, style="gradient"):
        """Create animated gradient background."""
        def make_frame(t):
            frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)
            # Animated gradient
            progress = t / duration
            r = int(10 + 20 * np.sin(progress * np.pi))
            g = int(5 + 15 * np.sin(progress * np.pi + 1))
            b = int(30 + 40 * np.sin(progress * np.pi + 2))
            
            for y in range(self.h):
                ratio = y / self.h
                frame[y, :] = [
                    int(r + (20 - r) * ratio),
                    int(g + (10 - g) * ratio),
                    int(b + (80 - b) * ratio)
                ]
            return frame

        return VideoClip(make_frame, duration=duration).set_fps(self.fps)

    def compose_video(self, script_file, audio_path, 
                      avatar_a_path, avatar_b_path, timings_file):
        with open(script_file) as f:
            script = json.load(f)
        with open(timings_file) as f:
            timings = json.load(f)

        audio = AudioFileClip(audio_path)
        duration = audio.duration
        slug = Path(script_file).stem

        # Background
        bg = self.create_background(duration)

        # Character clips
        char_a = VideoFileClip(avatar_a_path).resize(width=480)
        char_b = VideoFileClip(avatar_b_path).resize(width=480)

        # Position characters
        char_a = char_a.set_position((40, self.h - char_a.h - 300))
        char_b = char_b.set_position((self.w - char_b.w - 40, 
                                       self.h - char_b.h - 300))

        # Highlight active speaker
        clips = [bg]
        for timing in timings:
            active_char = timing["character"]
            start = timing["start"]
            end = timing["end"]

            if active_char == "ALEX":
                highlight = char_a.subclip(start, end)
                dim = char_b.subclip(start, end).fl_image(
                    lambda f: (f * 0.5).astype("uint8"))
            else:
                highlight = char_b.subclip(start, end)
                dim = char_a.subclip(start, end).fl_image(
                    lambda f: (f * 0.5).astype("uint8"))

        # Simple composite (full clips, speaker highlighting via brightness)
        clips.extend([char_a, char_b])
        
        # Compose
        final = CompositeVideoClip(clips, size=(self.w, self.h))
        final = final.set_audio(audio)

        # Add background music
        bgm_path = "assets/music/chill_tech.mp3"
        if Path(bgm_path).exists():
            bgm = AudioFileClip(bgm_path).volumex(0.08)
            bgm = bgm.subclip(0, duration)
            mixed = CompositeAudioClip([audio, bgm])
            final = final.set_audio(mixed)

        out_path = self.output_dir / f"{slug}_raw.mp4"
        final.write_videofile(
            str(out_path),
            fps=self.fps,
            codec="libx264",
            audio_codec="aac",
            preset="fast",
            threads=4
        )
        return str(out_path)