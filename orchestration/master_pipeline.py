# orchestration/master_pipeline.py

import json, logging
from pathlib import Path
from datetime import datetime

# Import all phases
from phases.p02_trends.trend_scraper import TrendScraper
from phases.p03_scoring.topic_scorer import TopicScorer
from phases.p04_scripts.script_generator import ScriptGenerator
from phases.p05_dialogue.dialogue_enricher import enrich_dialogue
from phases.p06_voice.voice_generator import VoiceGenerator
from phases.p07_avatar.avatar_generator import DIDGenerator
from phases.p08_video.video_editor import VideoEditor
from phases.p09_captions.subtitle_generator import SubtitleGenerator
from phases.p10_metadata.metadata_generator import MetadataGenerator
from phases.p11_upload.youtube_uploader import YouTubeUploader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/pipeline.log"),
        logging.StreamHandler()
    ]
)

def run_pipeline(config, dry_run=False):
    log = logging.getLogger("pipeline")
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    log.info(f"🚀 Pipeline run {run_id} started")

    try:
        # Phase 2: Trends
        log.info("Phase 2: Scraping trends...")
        scraper = TrendScraper(config)
        raw_topics_file = scraper.run()

        # Phase 3: Scoring
        log.info("Phase 3: Scoring topics...")
        scorer = TopicScorer(config["OPENAI_API_KEY"])
        selected_file = scorer.filter_and_rank(raw_topics_file, top_n=3)

        with open(selected_file) as f:
            topics = json.load(f)

        for topic in topics[:2]:  # process top 2 topics
            log.info(f"Processing: {topic['topic'][:50]}")

            try:
                # Phase 4: Script
                gen = ScriptGenerator(config["OPENAI_API_KEY"])
                script_file = gen.generate(topic)

                # Phase 5: Dialogue enrichment
                enrich_dialogue(script_file, config["OPENAI_API_KEY"])

                # Phase 6: Voice
                voice_gen = VoiceGenerator(config)
                audio_path, timings_file = voice_gen.merge_audio_track(script_file)

                # Phase 7: Avatars
                avatar_gen = DIDGenerator(config.get("DID_API_KEY"))
                avatar_a = avatar_gen.create_talking_video(audio_path, "A")
                avatar_b = avatar_gen.create_talking_video(audio_path, "B")

                # Phase 8: Video editing
                editor = VideoEditor(config)
                raw_video = editor.compose_video(
                    script_file, audio_path, avatar_a, avatar_b, timings_file)

                # Phase 9: Captions
                sub_gen = SubtitleGenerator()
                words = sub_gen.transcribe_with_timestamps(audio_path)
                srt_path = sub_gen.words_to_srt(words, raw_video.replace(".mp4", ".srt"))
                final_video = sub_gen.burn_captions_ffmpeg(
                    raw_video, srt_path, raw_video.replace("_raw.mp4", "_final.mp4"))

                # Phase 10: Metadata + thumbnail
                meta_gen = MetadataGenerator(config["OPENAI_API_KEY"])
                metadata, _ = meta_gen.generate_metadata(script_file)
                thumbnail = meta_gen.generate_thumbnail(final_video, metadata, script_file)

                if not dry_run:
                    # Phase 11: Upload
                    uploader = YouTubeUploader()
                    video_id = uploader.upload_short(final_video, thumbnail, metadata)
                    log.info(f"✅ Uploaded: youtube.com/shorts/{video_id}")
                else:
                    log.info(f"🧪 Dry run complete: {final_video}")

            except Exception as e:
                log.error(f"❌ Failed for topic '{topic['topic']}': {e}", exc_info=True)
                continue  # don't break full run on single topic failure

    except Exception as e:
        log.critical(f"Pipeline failure: {e}", exc_info=True)
        raise

    log.info(f"✅ Pipeline run {run_id} complete")

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv("config/.env", override=False)
    load_dotenv(".env", override=False)

    config = dict(os.environ)
    run_pipeline(config, dry_run=False)