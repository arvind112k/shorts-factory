# phases/p03_scoring/topic_scorer.py

import json, re
from openai import OpenAI
from pathlib import Path

SCORING_PROMPT = """
You are a viral YouTube Shorts content strategist specializing in AI education.

Score the following topic for a 30-60s educational AI/ML Short targeted at beginners.

Topic: "{topic}"

Score each dimension 1-10:
1. VIRALITY - Is this trending, surprising, or shareable?
2. BEGINNER_APPEAL - Can a complete beginner understand it in 60s?
3. EDUCATIONAL_VALUE - Does it teach something genuinely useful?
4. HOOK_POTENTIAL - Can it start with a hook that stops scrollers?
5. DIALOGUE_FIT - Does it work as a 2-person Q&A conversation?

Return ONLY valid JSON:
{{
  "topic": "...",
  "virality": 8,
  "beginner_appeal": 7,
  "educational_value": 9,
  "hook_potential": 8,
  "dialogue_fit": 9,
  "composite_score": 8.2,
  "hook_idea": "Did you know your phone can run AI models locally?",
  "reject_reason": null
}}

If composite_score < 6.0, set reject_reason to a brief explanation.
"""

class TopicScorer:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)
        self.output_dir = Path("data/topics")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def score_topic(self, topic_title):
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",  # cheap + fast for scoring
            messages=[{
                "role": "user",
                "content": SCORING_PROMPT.format(topic=topic_title)
            }],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        return json.loads(response.choices[0].message.content)

    def filter_and_rank(self, raw_topics_file, top_n=5):
        with open(raw_topics_file) as f:
            topics = json.load(f)

        scored = []
        for item in topics[:30]:  # limit API calls
            result = self.score_topic(item["title"])
            if result.get("reject_reason") is None:
                result["original"] = item
                scored.append(result)

        scored.sort(key=lambda x: x["composite_score"], reverse=True)
        top = scored[:top_n]

        output_file = self.output_dir / "selected_topics.json"
        with open(output_file, "w") as f:
            json.dump(top, f, indent=2)

        print(f"✅ Selected {len(top)} topics")
        for t in top:
            print(f"  {t['composite_score']:.1f} — {t['topic'][:60]}")

        return str(output_file)