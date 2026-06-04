# Shorts Factory

AI YouTube Shorts Factory is a modular automated workflow for generating trending AI/ML shorts.

## What is included

- Trend scraping from Reddit, ArXiv, HackerNews
- AI topic scoring
- Script generation and dialogue enrichment
- TTS voice generation with ElevenLabs / Edge-TTS fallback
- Avatar video fallback generation for local testing
- Video composition, captions, metadata, and YouTube upload support

## Setup

1. Create and activate a Python virtual environment.

   Windows:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:
   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

3. Install FFmpeg and add it to your PATH.

4. Copy configuration placeholders.
   - `config/.env` is populated with placeholder keys.
   - Fill in your API keys and IDs in `config/.env` or root `.env`.

5. Run the pipeline:
   ```powershell
   python orchestration\master_pipeline.py
   ```

## Notes

- `master_pipeline.py` loads both `config/.env` and root `.env` so either file can provide secrets.
- If ElevenLabs or D-ID are not available, the repo now falls back to free local voice and avatar generation paths.
- Data output folders are created automatically under `data/`.

## Files updated

- `phases/p04_scripts/script_generator.py`
- `phases/p05_dialogue/dialogue_enricher.py`
- `phases/p06_voice/voice_generator.py`
- `phases/p07_avatar/avatar_generator.py`
- `phases/p03_scoring/topic_scorer.py`
- `orchestration/master_pipeline.py`
- `config/.env`
- `config/settings.yaml`
- `README.md`
- `requirements.txt`
- `SETUP_REPORT.md`
