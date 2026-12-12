import json
import os
import re
import sys
import time
import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
COMMENTS_URL = "https://www.googleapis.com/youtube/v3/commentThreads?part=snippet"


class YouTubeCommentEngine:
    def __init__(self, cfg: dict):
        self.runner_file = cfg.get("runner_file", "")
        self.log_path = cfg.get("log_path", "youtube_bot.log")
        self.action = cfg.get("action", "YouTube Post Comment")
        self.raw_target = cfg.get("target", "").strip()
        self.video_id = self._extract_video_id(self.raw_target)
        self.messages = cfg.get("messages", [])
        self.prefix = cfg.get("prefix", "").strip()
        self.delay = max(2, int(cfg.get("delay", 5)))
        self.ai_enabled = bool(cfg.get("ai_enabled", False))
        self.ai_api_key = cfg.get("ai_api_key", "").strip()
        self.ai_prompt = cfg.get("ai_prompt", "").strip()

        self.client_id = (cfg.get("client_id") or os.getenv("YT_CLIENT_ID") or "").strip()
        self.client_secret = (cfg.get("client_secret") or os.getenv("YT_CLIENT_SECRET") or "").strip()
        self.refresh_token = (cfg.get("refresh_token") or os.getenv("YT_REFRESH_TOKEN") or "").strip()

        self.access_token = ""
        self.token_expiry = 0.0
        self.session = requests.Session()

    def log(self, msg: str):
        os.makedirs(os.path.dirname(self.log_path) or ".", exist_ok=True)
        with open(self.log_path, "a", encoding="utf-8") as lf:
            lf.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")

    @staticmethod
    def _extract_video_id(target: str) -> str:
        if not target:
            return ""
        target = target.strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{6,20}", target):
            return target
        patterns = [
            r"(?:v=|/v/|/embed/|/shorts/)([A-Za-z0-9_-]{6,20})",
            r"youtu\.be/([A-Za-z0-9_-]{6,20})",
        ]
        for pat in patterns:
            m = re.search(pat, target)
            if m:
                return m.group(1)
        return ""

    def _ensure_access_token(self, force_refresh: bool = False) -> str:
        now = time.time()
        if not force_refresh and self.access_token and now < (self.token_expiry - 60):
            return self.access_token

        if not (self.client_id and self.client_secret and self.refresh_token):
            raise RuntimeError("Missing OAuth client_id, client_secret, or refresh_token.")

        resp = self.session.post(
            TOKEN_URL,
            data={
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self.refresh_token,
                "grant_type": "refresh_token",
            },
            timeout=20,
        )
        data = resp.json()
        if resp.status_code != 200 or "access_token" not in data:
            raise RuntimeError(f"OAuth token refresh failed ({resp.status_code}): {data}")

        self.access_token = data["access_token"]
        expires_in = int(data.get("expires_in", 3599))
        self.token_expiry = now + expires_in
        return self.access_token

    def get_ai_comment(self, round_idx: int):
        if not self.ai_api_key:
            return None
        try:
            headers = {
                "Authorization": f"Bearer {self.ai_api_key}",
                "Content-Type": "application/json",
            }
            sys_prompt = (
                self.ai_prompt
                or "You are an active YouTube viewer. Write a short, engaging, natural 1-line comment for a YouTube video."
            )
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": f"Write unique short comment #{round_idx + 1}"},
                ],
                "temperature": 0.9,
                "max_tokens": 80,
            }
            res = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=15,
            )
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            self.log(f"⚠️ AI Comment Error: {str(e)}")
        return None

    def post_comment(self, comment_text: str) -> bool:
        if not self.video_id:
            self.log(f"❌ Invalid or missing YouTube video ID in target: '{self.raw_target}'")
            return False

        try:
            token = self._ensure_access_token()
        except Exception as e:
            self.log(f"❌ Token Error: {str(e)}")
            return False

        payload = {
            "snippet": {
                "videoId": self.video_id,
                "topLevelComment": {
                    "snippet": {
                        "textOriginal": comment_text,
                    }
                },
            }
        }

        for attempt in range(2):
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }
            try:
                res = self.session.post(COMMENTS_URL, headers=headers, json=payload, timeout=20)
                if res.status_code in (200, 201):
                    data = res.json()
                    comment_id = data.get("id", "")
                    self.log(f"✅ [YouTube API v3] Posted ({comment_id}): {comment_text}")
                    return True

                if res.status_code == 401 and attempt == 0:
                    self.log("🔄 Access token expired/unauthorized, refreshing token...")
                    token = self._ensure_access_token(force_refresh=True)
                    continue

                self.log(f"❌ YouTube API HTTP {res.status_code}: {res.text[:220]}")
                return False
            except Exception as e:
                self.log(f"❌ YouTube Post Request Error: {str(e)}")
                return False

        return False

    def run_forever(self):
        self.log(f"▶️ Starting YouTube Data API v3 Comment Engine ({self.action})...")
        if not self.video_id:
            self.log(f"⚠️ Warning: Could not parse video ID from target '{self.raw_target}'")

        idx = 0
        while True:
            if self.runner_file and not os.path.exists(self.runner_file):
                self.log("⏹️ YouTube Comment worker stopped.")
                break

            raw_msg = ""
            if self.ai_enabled and self.ai_api_key:
                ai_txt = self.get_ai_comment(idx)
                if ai_txt:
                    raw_msg = ai_txt

            if not raw_msg and self.messages:
                raw_msg = self.messages[idx % len(self.messages)].strip()
            elif not raw_msg:
                raw_msg = "🔥 Zabardast video!"

            final_comment = f"{self.prefix} {raw_msg}".strip() if self.prefix else raw_msg
            self.post_comment(final_comment)

            idx += 1
            time.sleep(self.delay)


def main():
    if len(sys.argv) < 2:
        print("Usage: python youtube_worker.py <config_json_path>")
        sys.exit(1)
    cfg_path = sys.argv[1]
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    engine = YouTubeCommentEngine(cfg)
    engine.run_forever()


if __name__ == "__main__":
    main()
