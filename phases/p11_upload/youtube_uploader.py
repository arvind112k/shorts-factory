# phases/p11_upload/youtube_uploader.py

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
import json
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube"]

class YouTubeUploader:
    def __init__(self):
        self.youtube = self._authenticate()
        self.output_dir = Path("data/uploads")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _authenticate(self):
        creds = None
        token_path = Path("config/token.json")
        secret_path = Path("config/client_secret.json")

        if token_path.exists():
            creds = Credentials.from_authorized_user_file(
                str(token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(secret_path), SCOPES)
                creds = flow.run_local_server(port=0)
            with open(token_path, "w") as f:
                f.write(creds.to_json())

        return build("youtube", "v3", credentials=creds)

    def upload_short(self, video_path, thumbnail_path, metadata):
        """Upload video as YouTube Short."""
        body = {
            "snippet": {
                "title": metadata["youtube_title"],
                "description": metadata["description"],
                "tags": metadata["tags"],
                "categoryId": metadata.get("category_id", "28"),
                "defaultLanguage": "en",
                "defaultAudioLanguage": "en"
            },
            "status": {
                "privacyStatus": "public",  # or "private" for testing
                "selfDeclaredMadeForKids": False,
                "madeForKids": False
            }
        }

        insert_request = self.youtube.videos().insert(
            part=",".join(body.keys()),
            body=body,
            media_body=MediaFileUpload(
                str(video_path),
                chunksize=-1,
                resumable=True,
                mimetype="video/mp4"
            )
        )

        print("📤 Uploading to YouTube...")
        response = None
        while response is None:
            status, response = insert_request.next_chunk()
            if status:
                print(f"  Progress: {int(status.progress() * 100)}%")

        video_id = response["id"]
        print(f"✅ Uploaded: https://youtube.com/shorts/{video_id}")

        # Upload thumbnail
        if thumbnail_path and Path(thumbnail_path).exists():
            self.youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
            ).execute()
            print("✅ Thumbnail uploaded")

        # Save upload record
        record = {
            "video_id": video_id,
            "title": metadata["youtube_title"],
            "url": f"https://youtube.com/shorts/{video_id}",
            "uploaded_at": str(Path(video_path).stat().st_mtime)
        }
        record_path = self.output_dir / f"{video_id}.json"
        with open(record_path, "w") as f:
            json.dump(record, f, indent=2)

        return video_id