# phases/p04_scripts/script_generator.py

import json
import re
from pathlib import Path
from openai import OpenAI

SCRIPT_PROMPT = """
You are a viral YouTube Shorts scriptwriter for AI/ML educational content.

Write a complete script for a {duration}-second YouTube Short.

Topic: {topic}
Hook idea: {hook_idea}
Style: Fast-paced, beginner-friendly, {language}
Format: Two characters — Alex (beginner) and Sam (expert)

RULES:
- Start with the hook immediately, no intro music wait
- Alex asks ONE clear question per exchange
- Sam explains in simple words (max 8th grade level)
- Use analogies to everyday things
- No jargon without instant explanation
- End with a curiosity hook ("Follow for Part 2" or a cliffhanger fact)
- Total word count: {word_count} words (~{duration}s at 150 wpm)

OUTPUT FORMAT — valid JSON only:
{{
  "title": "Short, punchy title",
  "hook": "Opening line text",
  "script": [
    {{"character": "SAM", "line": "Did you know..."}},
    {{"character": "ALEX", "line": "Wait, seriously?"}},
    ...
  ],
  "cta": "Follow for more AI secrets!",
  "tags": ["AI", "MachineLearning", "TechTips"],
  "duration_estimate": 45
}}
"""

class ScriptGenerator:
    def __init__(self, api_key, model="gpt-4o"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.output_dir = Path("data/scripts")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, topic_data, duration=45, language="English"):
        word_count = int(duration * 2.5)  # ~150wpm
        prompt = SCRIPT_PROMPT.format(
            topic=topic_data["topic"],
            hook_idea=topic_data["hook_idea"],
            duration=duration,
            word_count=word_count,
            language=language
        )
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.8
        )
        script = json.loads(response.choices[0].message.content)
        
        # Save
        slug = re.sub(r'[^a-z0-9]+', '_', script["title"].lower())[:40]
        out = self.output_dir / f"{slug}.json"
        with open(out, "w") as f:
            json.dump(script, f, indent=2)
        
        print(f"✅ Script: {script['title']} ({script['duration_estimate']}s)")
        return str(out)