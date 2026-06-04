import requests
import json
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from moviepy import AudioFileClip
from phases.p07_avatar.simple_avatar import create_simple_avatar_clip

class DIDGenerator:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.base_url = "https://api.d-id.com"
        self.headers = {
            "Authorization": f"Basic {api_key}" if api_key else "",
            "Content-Type": "application/json"
        }
        self.output_dir = Path("data/video/avatars")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir = Path("assets/characters")
        self.assets_dir.mkdir(parents=True, exist_ok=True)

    def create_talking_video(self, audio_path, character="A"):
        image_url = self.get_character_image_url(character)

        if not self.api_key or "your-cdn.com" in image_url:
            return self._create_local_avatar_video(audio_path, character)

        payload = {
            "source_url": image_url,
            "script": {
                "type": "audio",
                "audio_url": self.upload_audio(audio_path)
            },
            "config": {
                "fluent": True,
                "pad_audio": 0.0,
                "stitch": True
            }
        }
        r = requests.post(f"{self.base_url}/talks", json=payload, headers=self.headers)
        r.raise_for_status()
        talk_id = r.json()["id"]
        return self.poll_video(talk_id, character)

    def upload_audio(self, audio_path):
        raise NotImplementedError(
            "Remote D-ID audio upload is not implemented in this repo."
            " Use local fallback by leaving DID_API_KEY unset or provide a custom audio_url."
        )

    def download_video(self, video_url, talk_id, character):
        out_path = self.output_dir / f"{talk_id}_{character}.mp4"
        with requests.get(video_url, stream=True) as r:
            r.raise_for_status()
            with open(out_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        return str(out_path)

    def _create_local_avatar_video(self, audio_path, character):
        image_path = self._ensure_character_image(character)
        audio_clip = AudioFileClip(str(audio_path))
        duration = audio_clip.duration
        clip = create_simple_avatar_clip(str(audio_path), str(image_path), duration)
        out_path = self.output_dir / f"{Path(audio_path).stem}_{character}.mp4"
        clip.write_videofile(
            str(out_path),
            fps=24,
            codec="libx264",
            audio_codec="aac",
            verbose=False,
            logger=None
        )
        return str(out_path)

    def _ensure_character_image(self, character):
        image_path = self.assets_dir / f"character_{character}.png"
        if image_path.exists():
            return image_path
        img = Image.new("RGB", (720, 1280), (24, 33, 68))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 220)
        except Exception:
            font = ImageFont.load_default()
        text = "A" if character == "A" else "B"
        w, h = draw.textsize(text, font=font)
        draw.text(((720 - w) / 2, (1280 - h) / 2), text, font=font, fill="white")
        img.save(image_path)
        return image_path

    def poll_video(self, talk_id, character, max_wait=120):
        for _ in range(max_wait // 5):
            time.sleep(5)
            r = requests.get(f"{self.base_url}/talks/{talk_id}", headers=self.headers)
            data = r.json()
            if data["status"] == "done":
                video_url = data["result_url"]
                return self.download_video(video_url, talk_id, character)
            elif data["status"] == "error":
                raise Exception(f"D-ID error: {data}")
        raise TimeoutError("Avatar generation timed out")

    def get_character_image_url(self, character):
        images = {
            "A": "https://your-cdn.com/character_a.png",
            "B": "https://your-cdn.com/character_b.png"
        }
        return images.get(character, images["A"])
