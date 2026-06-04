# phases/p07_avatar/simple_avatar.py
# Fallback for zero budget

from moviepy import ImageClip, AudioFileClip
from PIL import Image
import numpy as np

def create_simple_avatar_clip(audio_path, character_img, duration):
    """
    Simple approach: character image with speaking animation
    (subtle scale pulse to simulate talking)
    """
    img = ImageClip(character_img, duration=duration)
    img = img.resize(height=600)
    
    # Pulse animation to simulate talking
    def scale_fn(t):
        import math
        pulse = 1 + 0.02 * math.sin(t * 8)  # subtle pulse
        return pulse
    
    animated = img.resize(lambda t: (
        int(img.w * scale_fn(t)),
        int(img.h * scale_fn(t))
    ))
    
    audio = AudioFileClip(audio_path)
    return animated.set_audio(audio)