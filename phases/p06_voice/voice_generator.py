# phases/p06_voice/voice_generator.py

from elevenlabs import ElevenLabs, VoiceSettings
from pathlib import Path
import asyncio
import edge_tts
import json
from pydub import AudioSegment

class VoiceGenerator:
    def __init__(self, config):
        self.config = config
        self.el = None
        if config.get("ELEVENLABS_API_KEY"):
            self.el = ElevenLabs(api_key=config["ELEVENLABS_API_KEY"])
        self.output_dir = Path("data/audio")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_elevenlabs(self, text, voice_id, emotion, output_path):
        if not self.el or not voice_id:
            print("⚠️ ElevenLabs API unavailable or voice ID missing; using Edge-TTS fallback")
            asyncio.run(self.generate_edge_tts(text, self._character_from_voice_id(voice_id), output_path))
            return str(output_path)

        stability = {"calm": 0.8, "excited": 0.4, "curious": 0.6}.get(emotion, 0.6)
        style = {"excited": 0.8, "enthusiastic": 0.7, "calm": 0.2}.get(emotion, 0.4)

        try:
            audio = self.el.text_to_speech.convert(
                voice_id=voice_id,
                text=text,
                model_id="eleven_turbo_v2_5",
                voice_settings=VoiceSettings(
                    stability=stability,
                    similarity_boost=0.75,
                    style=style,
                    use_speaker_boost=True
                )
            )
            with open(output_path, "wb") as f:
                for chunk in audio:
                    f.write(chunk)
            return str(output_path)
        except Exception as e:
            print(f"⚠️ ElevenLabs TTS failed: {e}. Falling back to Edge-TTS")
            asyncio.run(self.generate_edge_tts(text, self._character_from_voice_id(voice_id), output_path))
            return str(output_path)

    def _character_from_voice_id(self, voice_id):
        if voice_id == self.config.get("ELEVENLABS_VOICE_B"):
            return "SAM"
        return "A"

    async def generate_edge_tts(self, text, character, output_path):
        # Free fallback
        voice = "en-US-AriaNeural" if character == "SAM" else "en-US-GuyNeural"
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        return output_path

    def merge_audio_track(self, script_file):
        """Merge all character lines into one audio file with pauses."""
        with open(script_file) as f:
            script = json.load(f)

        slug = Path(script_file).stem
        combined = AudioSegment.empty()
        segment_timings = []  # for subtitle sync
        current_time = 0

        for i, line in enumerate(script.get("enriched_dialogue", script["script"])):
            char = line["character"]
            text = line["text"] if "text" in line else line["line"]
            pause = line.get("pause_after", 0.5)
            voice_id = self.config.get(f"ELEVENLABS_VOICE_{char[-1]}")

            audio_path = self.output_dir / f"{slug}_line_{i:03d}.mp3"
            self.generate_elevenlabs(text, voice_id, 
                                     line.get("emotion","calm"), audio_path)
            
            segment = AudioSegment.from_mp3(audio_path)
            segment_timings.append({
                "start": current_time / 1000,
                "end": (current_time + len(segment)) / 1000,
                "character": char,
                "text": text
            })

            combined += segment
            combined += AudioSegment.silent(duration=int(pause * 1000))
            current_time += len(segment) + int(pause * 1000)

        out_path = self.output_dir / f"{slug}_full_audio.mp3"
        combined.export(str(out_path), format="mp3", bitrate="192k")
        
        # Save timings for subtitle sync
        timings_path = self.output_dir / f"{slug}_timings.json"
        with open(timings_path, "w") as f:
            json.dump(segment_timings, f, indent=2)

        print(f"✅ Audio: {out_path} ({len(combined)/1000:.1f}s)")
        return str(out_path), str(timings_path)