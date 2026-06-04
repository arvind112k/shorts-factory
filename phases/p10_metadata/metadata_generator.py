# phases/p10_metadata/metadata_generator.py

from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont
import json, textwrap
from pathlib import Path

METADATA_PROMPT = """
Generate YouTube Shorts metadata for this video.

Script title: {title}
Topic: {topic}
Tags from script: {tags}
Hook: {hook}

Return JSON:
{{
  "youtube_title": "Catchy title under 60 chars with emoji",
  "description": "First line is a hook. Then 3-4 lines of context. Include relevant hashtags. Under 500 chars total.",
  "tags": ["tag1", "tag2", ...],  // 15-20 tags, mix broad and specific
  "hashtags": ["#Shorts", "#AI", "#MachineLearning"],
  "category_id": "28",  // Science & Technology
  "default_language": "en",
  "thumbnail_text": "Bold 3-5 word headline for thumbnail",
  "thumbnail_subtext": "Short supporting line"
}}
"""

class MetadataGenerator:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)
        self.output_dir = Path("data/thumbnails")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_metadata(self, script_file):
        with open(script_file) as f:
            script = json.load(f)

        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": METADATA_PROMPT.format(
                title=script["title"],
                topic=script.get("topic", script["title"]),
                tags=script.get("tags", []),
                hook=script["hook"]
            )}],
            response_format={"type": "json_object"},
            temperature=0.7
        )
        metadata = json.loads(response.choices[0].message.content)
        
        # Save metadata
        meta_path = self.output_dir / f"{Path(script_file).stem}_metadata.json"
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)
        
        return metadata, str(meta_path)

    def generate_thumbnail(self, video_path, metadata, script_file):
        """Extract frame from video and overlay text."""
        import subprocess
        
        slug = Path(script_file).stem
        frame_path = self.output_dir / f"{slug}_frame.jpg"
        thumb_path = self.output_dir / f"{slug}_thumbnail.jpg"

        # Extract best frame (at 3 seconds)
        subprocess.run([
            "ffmpeg", "-i", str(video_path),
            "-ss", "3", "-vframes", "1",
            "-vf", "scale=1280:720",
            str(frame_path), "-y"
        ], check=True)

        # Overlay text
        img = Image.open(frame_path)
        img = img.resize((1280, 720))
        draw = ImageDraw.Draw(img)

        # Dark overlay for readability
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 140))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)

        # Title text
        try:
            font_big = ImageFont.truetype("assets/fonts/Arial_Black.ttf", 72)
            font_sm = ImageFont.truetype("assets/fonts/Arial.ttf", 36)
        except:
            font_big = ImageFont.load_default()
            font_sm = font_big

        title = metadata["thumbnail_text"]
        draw.text((640, 300), title, font=font_big, fill="white",
                  anchor="mm", stroke_width=3, stroke_fill="black")
        draw.text((640, 420), metadata["thumbnail_subtext"],
                  font=font_sm, fill="#FFD700", anchor="mm")

        img.save(str(thumb_path), quality=95)
        return str(thumb_path)