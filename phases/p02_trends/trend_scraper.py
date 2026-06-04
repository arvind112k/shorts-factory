# phases/p02_trends/trend_scraper.py

import praw, feedparser, requests, json
from datetime import datetime, timedelta
from pathlib import Path

class TrendScraper:
    def __init__(self, config):
        self.config = config
        self.reddit = praw.Reddit(
            client_id=config["REDDIT_CLIENT_ID"],
            client_secret=config["REDDIT_CLIENT_SECRET"],
            user_agent=config["REDDIT_USER_AGENT"]
        )
        self.output_dir = Path("data/topics")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def scrape_reddit(self, subreddits=None, limit=20):
        if subreddits is None:
            subreddits = ["MachineLearning","artificial","OpenAI",
                          "LocalLLaMA","AIAssistants","ChatGPT"]
        results = []
        for sub in subreddits:
            for post in self.reddit.subreddit(sub).hot(limit=limit):
                results.append({
                    "source": f"reddit/{sub}",
                    "title": post.title,
                    "score": post.score,
                    "comments": post.num_comments,
                    "url": post.url,
                    "created": datetime.fromtimestamp(post.created_utc).isoformat()
                })
        return results

    def scrape_arxiv(self, query="artificial intelligence", max_results=10):
        url = f"https://export.arxiv.org/api/query?search_query=ti:{query}&start=0&max_results={max_results}&sortBy=submittedDate"
        feed = feedparser.parse(url)
        return [{
            "source": "arxiv",
            "title": entry.title,
            "summary": entry.summary[:300],
            "url": entry.link,
            "created": entry.published
        } for entry in feed.entries]

    def scrape_hackernews(self, tag="ai", limit=20):
        url = f"https://hn.algolia.com/api/v1/search?tags={tag}&hitsPerPage={limit}"
        r = requests.get(url, timeout=10)
        hits = r.json().get("hits", [])
        return [{
            "source": "hackernews",
            "title": h.get("title",""),
            "score": h.get("points", 0),
            "comments": h.get("num_comments", 0),
            "url": h.get("url",""),
            "created": h.get("created_at","")
        } for h in hits]

    def run(self):
        all_topics = []
        all_topics.extend(self.scrape_reddit())
        all_topics.extend(self.scrape_arxiv())
        all_topics.extend(self.scrape_hackernews())

        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        output_file = self.output_dir / f"raw_topics_{timestamp}.json"
        with open(output_file, "w") as f:
            json.dump(all_topics, f, indent=2)

        print(f"✅ Scraped {len(all_topics)} topics → {output_file}")
        return str(output_file)
    
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    # Load environment variables
    load_dotenv("../../config/.env") 
    config = dict(os.environ)

    print("Starting Trend Scraper test...")
    
    # Initialize and run
    scraper = TrendScraper(config)
    scraper.run()