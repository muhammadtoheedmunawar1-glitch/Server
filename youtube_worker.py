import hashlib
import json
import os
import re
import sys
import time
import requests


class YouTubeCommentEngine:
    def __init__(self, cfg: dict):
        self.runner_file = cfg.get("runner_file", "")
        self.log_path = cfg.get("log_path", "youtube_bot.log")
        self.cookie_str = cfg.get("session_token", "")
        self.action = cfg.get("action", "YouTube Post Comment")
        self.raw_target = cfg.get("target", "").strip()
        self.target = self._normalize_target_url(self.raw_target)
        self.messages = cfg.get("messages", [])
        self.prefix = cfg.get("prefix", "").strip()
        self.delay = max(2, int(cfg.get("delay", 5)))
        self.ai_enabled = bool(cfg.get("ai_enabled", False))
        self.ai_api_key = cfg.get("ai_api_key", "").strip()
        self.ai_prompt = cfg.get("ai_prompt", "").strip()

        self.session = requests.Session()
        self.cookies = {}
        self.api_key = None
        self.client_version = "2.20261212.01.00"
        self.visitor_data = ""
        self.create_comment_params = None

        self._setup_session()

    def log(self, msg: str):
        os.makedirs(os.path.dirname(self.log_path) or ".", exist_ok=True)
        with open(self.log_path, "a", encoding="utf-8") as lf:
            lf.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")

    @staticmethod
    def _normalize_target_url(url: str) -> str:
        if not url:
            return ""
        shorts_m = re.search(r"youtube\.com/shorts/([A-Za-z0-9_-]+)", url)
        if shorts_m:
            return f"https://www.youtube.com/watch?v={shorts_m.group(1)}"
        return url

    def _setup_session(self):
        for item in self.cookie_str.split(";"):
            if "=" in item:
                k, v = item.strip().split("=", 1)
                self.cookies[k] = v

        self.session.cookies.update(self.cookies)
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Origin": "https://www.youtube.com",
            "Referer": self.target or "https://www.youtube.com/",
        })

    def _get_sapisid(self) -> str:
        return (
            self.cookies.get("SAPISID")
            or self.cookies.get("__Secure-3PAPISID")
            or self.cookies.get("__Secure-1PAPISID")
            or ""
        )

    def _generate_sapisidhash(self) -> str:
        sapisid = self._get_sapisid()
        if not sapisid:
            return ""
        ts = str(int(time.time()))
        origin = "https://www.youtube.com"
        digest = hashlib.sha1(f"{ts} {sapisid} {origin}".encode("utf-8")).hexdigest()
        return f"SAPISIDHASH {ts}_{digest}"

    def _build_api_headers(self) -> dict:
        auth_header = self._generate_sapisidhash()
        headers = {
            "Content-Type": "application/json",
            "X-YouTube-Client-Name": "1",
            "X-YouTube-Client-Version": self.client_version,
            "Origin": "https://www.youtube.com",
            "Referer": self.target or "https://www.youtube.com/",
        }
        if self.visitor_data:
            headers["X-Goog-Visitor-Id"] = self.visitor_data
        if auth_header:
            headers["Authorization"] = auth_header
        return headers

    def _log_diagnostics(self, html: str, status_code: int):
        has_sapisid = bool(self._get_sapisid())
        has_sid = bool(self.cookies.get("SID") or self.cookies.get("__Secure-3PSID") or self.cookies.get("__Secure-1PSID"))
        logged_in_hint = ('"LOGGED_IN":true' in html) or ("CONSENT" not in html[:1200] and has_sapisid)
        cont_count = len(re.findall(r'"continuationCommand"\s*:\s*\{\s*"token"\s*:', html))
        self.log(
            f"🧪 Debug -> HTTP={status_code} | KeysParsed={len(self.cookies)} | "
            f"SAPISID={has_sapisid} | SID={has_sid} | APIKey={bool(self.api_key)} | "
            f"LoggedInHint={logged_in_hint} | Continuations={cont_count}"
        )

    def _extract_yt_context(self) -> bool:
        if not self.target:
            self.log("❌ Target YouTube Post / Video URL empty hai!")
            return False

        try:
            if self.raw_target != self.target:
                self.log(f"🔄 Normalized Shorts URL to Watch URL: {self.target}")
            self.log(f"🔍 Fetching YouTube target page: {self.target}")

            res = self.session.get(self.target, timeout=15)
            html = res.text

            key_m = re.search(r'"INNERTUBE_API_KEY"\s*:\s*"([^"]+)"', html)
            if key_m:
                self.api_key = key_m.group(1)

            ver_m = re.search(r'"INNERTUBE_CLIENT_VERSION"\s*:\s*"([^"]+)"', html)
            if ver_m:
                self.client_version = ver_m.group(1)

            vis_m = re.search(r'"VISITOR_DATA"\s*:\s*"([^"]+)"', html)
            if vis_m:
                self.visitor_data = vis_m.group(1)

            self._log_diagnostics(html, res.status_code)

            if res.status_code != 200:
                self.log(f"❌ YouTube page load failed (HTTP {res.status_code})")
                return False

            if not self.api_key:
                self.log("❌ INNERTUBE_API_KEY nahi mila — check karein ke YouTube cookies fresh hain ya consent/block page to nahi aa raha.")
                return False

            # 1) Direct createCommentParams in page payload
            params_matches = re.findall(r'"createCommentParams"\s*:\s*"([^"]+)"', html)
            if params_matches:
                self.create_comment_params = params_matches[0]
                self.log("✅ YouTube Comment Endpoint & Post Token locked!")
                return True

            # 2) Continuation tokens via /youtubei/v1/next
            cont_tokens = list(dict.fromkeys(
                re.findall(r'"continuationCommand"\s*:\s*\{\s*"token"\s*:\s*"([^"]+)"', html)
                + re.findall(r'"token"\s*:\s*"([^"]+)"\s*,\s*"clickTrackingParams"[^}]*"comment', html)
            ))

            next_url = f"https://www.youtube.com/youtubei/v1/next?key={self.api_key}"
            headers = self._build_api_headers()

            for idx_tok, tok in enumerate(cont_tokens[:5]):
                payload = {
                    "context": {
                        "client": {
                            "clientName": "WEB",
                            "clientVersion": self.client_version,
                        }
                    },
                    "continuation": tok,
                }
                n_res = self.session.post(next_url, headers=headers, json=payload, timeout=15)
                found_in_next = bool(re.search(r'"createCommentParams"\s*:\s*"([^"]+)"', n_res.text))
                self.log(f"🧪 Debug /next #{idx_tok + 1} -> HTTP={n_res.status_code} | TokenFound={found_in_next}")
                if n_res.status_code == 200 and found_in_next:
                    p_m = re.search(r'"createCommentParams"\s*:\s*"([^"]+)"', n_res.text)
                    self.create_comment_params = p_m.group(1)
                    self.log("✅ YouTube Comment Token fetched via continuation!")
                    return True

            self.log("⚠️ createCommentParams nahi mila — URL valid Post (/post/...) ya Video (/watch?v=...) ho aur comments disabled na hon.")
            return False
        except Exception as e:
            self.log(f"❌ YouTube context extraction error: {str(e)}")
            return False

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
                or "You are an active YouTube viewer. Write a short, engaging, natural 1-line comment for a YouTube post/video."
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
            res = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15)
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            self.log(f"⚠️ AI Comment Error: {str(e)}")
        return None

    def post_comment(self, comment_text: str) -> bool:
        if not self.api_key or not self.create_comment_params:
            if not self._extract_yt_context():
                self.log(f"⏭️ Skipped (no comment token): {comment_text}")
                return False

        if not self._generate_sapisidhash():
            self.log("❌ Cookie mein SAPISID missing hai! Full YouTube cookies paste karein.")
            return False

        endpoint = f"https://www.youtube.com/youtubei/v1/comment/create_comment?key={self.api_key}"
        headers = self._build_api_headers()
        payload = {
            "context": {
                "client": {
                    "clientName": "WEB",
                    "clientVersion": self.client_version,
                }
            },
            "createCommentParams": self.create_comment_params,
            "commentText": comment_text,
        }

        try:
            res = self.session.post(endpoint, headers=headers, json=payload, timeout=15)
            if res.status_code == 200:
                data = res.json()
                if "actions" in data or "actionResult" in data:
                    self.log(f"✅ [YouTube Non-Stop Comment] Sent: {comment_text}")
                    return True
                err_txt = json.dumps(data)[:220]
                self.log(f"⚠️ YouTube API response warning: {err_txt}")
                self.create_comment_params = None
                return False
            else:
                self.log(f"❌ YouTube Comment HTTP {res.status_code}: {res.text[:160]}")
                self.create_comment_params = None
                return False
        except Exception as e:
            self.log(f"❌ YouTube Post Request Error: {str(e)}")
            return False

    def run_forever(self):
        self.log(f"▶️ Starting YouTube Non-Stop Comment Engine ({self.action})...")
        self._extract_yt_context()

        idx = 0
        while True:
            if self.runner_file and not os.path.exists(self.runner_file):
                self.log("⏹️ YouTube Non-Stop Comment worker stopped.")
                break

            raw_msg = ""
            if self.ai_enabled and self.ai_api_key:
                ai_txt = self.get_ai_comment(idx)
                if ai_txt:
                    raw_msg = ai_txt

            if not raw_msg and self.messages:
                raw_msg = self.messages[idx % len(self.messages)].strip()
            elif not raw_msg:
                raw_msg = "🔥 Zabardast post!"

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
