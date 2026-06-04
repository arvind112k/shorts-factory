import json
from openai import OpenAI

ENRICHMENT_PROMPT = """
You are an audio director preparing a script for TTS voice synthesis.

Add timing and emotion metadata to each line for natural speech.

Input script lines:
{lines}

For each line, output JSON with:
- "character": "ALEX" or "SAM"
- "text": original text
- "emotion": one of [excited, curious, calm, surprised, enthusiastic, thoughtful]
- "speed": one of [slow, normal, fast] — for pacing
- "pause_after": seconds to pause after this line (0.0 to 1.5)
- "emphasis_words": list of words to stress

Return a JSON array only.
"""


def enrich_dialogue(script_file, api_key):
    with open(script_file) as f:
        script = json.load(f)
    
    client = OpenAI(api_key=api_key)
    lines_text = json.dumps(script["script"], indent=2)
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", 
                   "content": ENRICHMENT_PROMPT.format(lines=lines_text)}],
        response_format={"type": "json_object"},
        temperature=0.4
    )
    
    enriched = json.loads(response.choices[0].message.content)
    script["enriched_dialogue"] = enriched
    
    with open(script_file, "w") as f:
        json.dump(script, f, indent=2)
    
    return script_file
