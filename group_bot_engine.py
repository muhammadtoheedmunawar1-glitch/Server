from datetime import datetime, timedelta, timezone
import io
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import requests

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

try:
    from flask import Flask, jsonify, request
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

try:
    import pyperclip
    PYPERCLIP_AVAILABLE = True
except ImportError:
    PYPERCLIP_AVAILABLE = False

BOT_PREFIX = "*"
MAX_ABUSE_WARNINGS = 3
PKT_TZ = timezone(timedelta(hours=5))

REACT_EMOJIS = [
    "❤️", "🔥", "😂", "😮", "👏", "💯", "✨",
    "👑", "🤩", "😎", "🙌", "💥", "🥰", "⚡"
]

ABUSE_WORDS = {
    "chutiya", "chutiye", "harami", "kamina", "kamine",
    "bhadwa", "madarchod", "behenchod", "gandu", "randi",
    "kutte", "kutta", "kutti", "bhosdike", "bsdk", "mc", "bc"
}

COMMANDS_50 = [
    "*help", "*groupchange", "*dp", "*pin", "*unpin",
    "*warn", "*unwarn", "*kick", "*ban", "*unban",
    "*mute", "*unmute", "*lock", "*unlock", "*slowmode",
    "*antilink", "*antiabuse", "*rules", "*info", "*admins",
    "*poetry", "*abuse", "*roast", "*joke", "*quote",
    "*fact", "*love", "*married", "*hug", "*print",
    "*song", "*namaz", "*setnamaz", "*welcome", "*welcomer",
    "*heartbeat", "*note", "*get", "*delnote", "*notes",
    "*afk", "*unafk", "*todo", "*todos", "*cleartodos",
    "*time", "*date", "*ping", "*alive", "*commands50"
]

# Har welcome par naye pyare styles (c_top, c_mid, c_bot, accent, badge_bg, layout_mode)
WELCOME_STYLES = [
    ((28, 12, 68), (168, 28, 126), (24, 96, 154), (255, 224, 72), (112, 18, 92), 0),
    ((14, 44, 76), (22, 142, 134), (42, 72, 162), (140, 252, 218), (14, 92, 98), 1),
    ((74, 14, 42), (194, 44, 74), (104, 24, 98), (255, 204, 102), (128, 22, 58), 2),
    ((34, 18, 82), (114, 38, 182), (218, 56, 138), (175, 245, 255), (76, 22, 134), 3),
    ((20, 54, 38), (42, 142, 88), (22, 86, 110), (255, 232, 105), (22, 98, 64), 4),
    ((66, 24, 14), (184, 86, 26), (98, 28, 72), (255, 218, 120), (124, 48, 18), 5),
    ((18, 24, 66), (72, 48, 158), (182, 46, 118), (255, 190, 225), (42, 26, 108), 6),
]

POETRY_LINES = [
    "Kuch ajeeb hai ishq ki ye duniya, yaad aate hain wo jo kabhi hamare na hue.",
    "Hazaaron gham hain zamane mein, magar teri muskurahat sab bhula deti hai.",
    "Raat bhar jagta hai ye dil sirf teri baaton ke sahare.",
    "Mohabbat ki kahani mein bas itna sa fasana hai, unhein sab kuch khabar hai aur humein sab kuch chhupana hai.",
    "Teri aankhon ke siwa duniya mein rakha kya hai, ye uthein subah chale, ye jhukein sham dhale.",
    "Humne bhi ek khwab sajaya tha, aankhon mein aansu aur honton pe muskurahat laya tha.",
    "Chaand taaron ki tamanna nahi mujhe, bas tera saath ho to har raat eid hai.",
    "Kuch lamhe aise hote hain jo zindagi bhar yaad rehte hain, aur kuch log bin kahe dil mein bas jaate hain.",
    "Dil ki gehraiyon se nikli har dua mein tera naam aata hai.",
    "Waqt guzar jaata hai par yaadein nahi jaatein, kuch rishte bin lafzon ke nibh jaate hain.",
    "Khamoshi bhi ek zubaan hoti hai, jo sirf dil samajhte hain.",
    "Tere jaane ke baad bhi ye dil tera intezar karta hai.",
    "Zindagi mein kabhi kisi ka dil mat dukhao, kyunki waqt sabka aata hai.",
    "Meri har khushi teri muskurahat se judi hai.",
    "Sitaron se aage jahan aur bhi hain, abhi ishq ke imtihan aur bhi hain.",
    "Tum mile to laga jaise har khushi mil gayi, warna zindagi to bas kat rahi thi.",
    "Dosti wo nahi jo jaan deti hai, dosti wo hai jo muskurane ki wajah deti hai.",
    "Shabnam ke qatron mein bhi tera aks nazar aata hai.",
    "Har shaam tere naam se roshan hoti hai.",
    "Apne andar ke noor ko kabhi bujhne mat dena, andheron mein wahi raasta dikhata hai."
]

ABUSE_LINES = [
    "Tameez se baat kar warna warning aur remove ho jayega!",
    "Zyada over smart na ban, group rules follow kar.",
    "Aukaat mein reh kar message kar warna 3 warnings ke baad bahar jayega.",
    "Apni zubaan ko lagam de, group mein izzat se baat kar!"
]

JOKES = [
    "Teacher: Tumhara homework kahan hai? Student: Sir, barish mein bheeg gaya. Teacher: Lekin barish to hui hi nahi! Student: Sir, aansuon ki barish!",
    "Dost wo hota hai jo musibat mein saath de... aur best friend wo hota hai jo musibat khud khadi kare!",
    "Mobile ki battery aur insaan ka sabr jab 1% par ho, tab dono bohot khatarnak hote hain!",
    "Biwi: Suno ji, mujhe aisa lagta hai main moti ho rahi hoon. Shohar: Nahi jaan, tum bilkul full HD lag rahi ho!",
    "Doctor: Aapko bhoolne ki bimari kab se hai? Patient: Kaun si bimari doctor sahab?",
    "Dost: Bhai aaj kal tu bohot serious rehta hai. Main: Bas yar, bank balance dekh kar muskuraana bhool gaya hoon!",
    "Chintu: Mummy agar main exam mein fail ho gaya to kya hoga? Mummy: Beta tu agle saal bhi yahin milega!",
    "Alarm clock duniya ka sabse be-reham insaan hai jo subah 6 baje bhi kehta hai: Uth ja bhai, duniya badalni hai!",
    "Shohar: Begum aaj khane mein kya hai? Begum: Sabr ka phal! Shohar: Par wo to meetha hota hai... Begum: Aaj namkeen hai!",
    "Dost: Bhai tera Wi-Fi kyun nahi chal raha? Main: Kyunki bill dene se pehle hi dil toot gaya!"
]

QUOTES = [
    "Mehnat itni khamoshi se karo ke kamyabi shor macha de.",
    "Jo log waqt ke saath badalte hain, waqt unhein badal deta hai.",
    "Apne khwabon ko zinda rakho, kyunki wahi tumhari pehchan hain."
]

FACTS = [
    "Insaan ka dimag jagte waqt itni bijli banata hai ke ek chhota bulb jal sakta hai.",
    "Octopus ke 3 dil aur 9 dimag hote hain.",
    "Shahad (Honey) kabhi kharab nahi hota, hazaaron saal baad bhi khaya ja sakta hai."
]

ROASTS = [
    "Tera dimag itna tez chalta hai ke kabhi kabhi tujhe khud samajh nahi aata tu bol kya raha hai!",
    "Tu group ka wo Wi-Fi hai jiske signals full hain par internet zero!",
    "Itna attitude mat dikha, teri selfie se zyada to mere error logs mein charm hai!"
]

DEFAULT_NAMAZ_TIMES = {
    "Fajr": "05:30",
    "Dhuhr": "12:15",
    "Asr": "15:45",
    "Maghrib": "17:15",
    "Isha": "19:30"
}


class GroupBotEngine:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.start_ts = time.time()
        self.runner_file = cfg.get("runner_file", "")
        self.log_path = cfg.get("log_path", "group_bot.log")
        self.media_dir = cfg.get("media_dir", "bot_media")
        self.platform = cfg.get("platform", "Facebook")
        self.session_token = cfg.get("session_token", "")
        self.extra_target = cfg.get("extra_target", "ALL")
        self.cached_uids = cfg.get("cached_uids", [])
        self.custom_lines = cfg.get("custom_lines", [])
        self.bot_tag = cfg.get("bot_tag", "")
        self.delay = max(3, int(cfg.get("delay", 4)))
        self.ai_enabled = bool(cfg.get("ai_enabled", False))
        self.ai_api_key = cfg.get("ai_api_key", "")
        self.ai_prompt = cfg.get("ai_prompt", "")
        self.namaz_times = cfg.get("namaz_times", DEFAULT_NAMAZ_TIMES)

        self.only_star_commands = bool(cfg.get("only_star_commands", True))
        self.react_enabled = bool(cfg.get("react_enabled", True))
        self.bot_is_admin = bool(cfg.get("bot_is_admin", True))

        self.flask_enabled = bool(cfg.get("flask_enabled", True))
        self.flask_host = cfg.get("flask_host", "0.0.0.0")
        self.flask_port = int(cfg.get("flask_port", 5050))

        self.seen_ids = set()
        self.last_msg_by_gid = {}
        self.known_users_by_gid = {}
        self.known_titles = {}
        self.user_name_cache = {}
        self.user_id_cache = {}
        self.user_dp_url_cache = {}
        self.active_groups = []

        self.warnings = {}
        self.muted_users = set()
        self.banned_users = set()
        self.pinned_msg = None
        self.slowmode_sec = 0
        self.notes = {}
        self.afk_users = {}
        self.todos = []

        self.poetry_idx = 0
        self.abuse_idx = 0
        self.welcome_style_idx = 0
        self.cmd50_style_idx = 0
        self.joke_pool = []
        self.last_react_emoji = None
        self.antilink_on = True
        self.antiabuse_on = True
        self.welcomer_on = True
        self.group_locked = False

        self.last_heartbeat_ts = time.time()
        self.sent_namaz_today = set()
        self.last_namaz_date = self.now_pkt().strftime("%Y-%m-%d")

        self.fb_session = None
        self.ig_client = None
        self.my_ig_user_id = None
        os.makedirs(self.media_dir, exist_ok=True)
        self._init_platform()
        self._start_flask_server()

    def now_pkt(self) -> datetime:
        return datetime.now(PKT_TZ)

    def log(self, msg: str):
        os.makedirs(os.path.dirname(self.log_path) or ".", exist_ok=True)
        with open(self.log_path, "a", encoding="utf-8") as lf:
            lf.write(f"[{self.now_pkt().strftime('%H:%M:%S')} PKT] {msg}\n")

    def fmt(self, text: str) -> str:
        return f"[{self.bot_tag}] {text}" if self.bot_tag else text

    def _get_font(self, size: int):
        if not PIL_AVAILABLE:
            return None
        font_candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/system/fonts/Roboto-Bold.ttf",
            "/system/fonts/DroidSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf"
        ]
        for fp in font_candidates:
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, size=size)
                except Exception:
                    pass
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    def _draw_gradient_bg(self, width: int, height: int, c_top=(18, 12, 48), c_mid=(68, 18, 86), c_bot=(18, 38, 82)):
        img = Image.new("RGB", (width, height), color=c_top)
        draw = ImageDraw.Draw(img)
        half = max(1, height // 2)
        for y in range(height):
            if y < half:
                t = y / half
                a, b = c_top, c_mid
            else:
                t = (y - half) / max(1, height - half)
                a, b = c_mid, c_bot
            r = int(a[0] + (b[0] - a[0]) * t)
            g = int(a[1] + (b[1] - a[1]) * t)
            bl = int(a[2] + (b[2] - a[2]) * t)
            draw.line([(0, y), (width, y)], fill=(r, g, bl))
        return img

    def copy_to_clipboard(self, text: str) -> bool:
        if not text:
            return False
        if PYPERCLIP_AVAILABLE:
            try:
                pyperclip.copy(text)
                return True
            except Exception:
                pass
        for cmd in (
            ["xclip", "-selection", "clipboard"],
            ["xsel", "--clipboard", "--input"],
            ["termux-clipboard-set"],
            ["wl-copy"]
        ):
            if shutil.which(cmd[0]):
                try:
                    subprocess.run(cmd, input=text.encode("utf-8"), timeout=5, check=False)
                    return True
                except Exception:
                    pass
        try:
            import tkinter as tk
            r = tk.Tk()
            r.withdraw()
            r.clipboard_clear()
            r.clipboard_append(text)
            r.update()
            r.destroy()
            return True
        except Exception:
            pass
        return False

    def get_system_metrics(self) -> dict:
        uptime_sec = int(time.time() - self.start_ts)
        metrics = {
            "platform": self.platform,
            "timezone": "PKT (UTC+5)",
            "uptime_sec": uptime_sec,
            "active_groups_count": len(self.active_groups),
            "seen_events_count": len(self.seen_ids),
            "pil_available": PIL_AVAILABLE,
            "psutil_available": PSUTIL_AVAILABLE,
            "flask_available": FLASK_AVAILABLE,
            "pyperclip_available": PYPERCLIP_AVAILABLE,
            "only_star_commands": self.only_star_commands,
            "bot_is_admin": self.bot_is_admin
        }
        if PSUTIL_AVAILABLE:
            try:
                proc = psutil.Process(os.getpid())
                metrics["cpu_percent"] = psutil.cpu_percent(interval=None)
                metrics["process_cpu_percent"] = proc.cpu_percent(interval=None)
                metrics["ram_mb"] = round(proc.memory_info().rss / (1024 * 1024), 2)
                metrics["system_ram_percent"] = psutil.virtual_memory().percent
            except Exception as e:
                metrics["psutil_error"] = str(e)
        return metrics

    def _start_flask_server(self):
        if not self.flask_enabled:
            return
        if not FLASK_AVAILABLE:
            self.log("⚠️ Flask not installed (`pip install flask`), web server skipped.")
            return

        app = Flask("GroupBotEngineWeb")
        engine_ref = self

        @app.route("/", methods=["GET"])
        def index():
            return jsonify({
                "bot": "DEVI ONFIRE GroupBotEngine",
                "status": "running",
                "metrics": engine_ref.get_system_metrics()
            })

        @app.route("/health", methods=["GET"])
        def health():
            return jsonify({"ok": True, "metrics": engine_ref.get_system_metrics()})

        @app.route("/stats", methods=["GET"])
        def stats():
            return jsonify({
                "metrics": engine_ref.get_system_metrics(),
                "active_groups": engine_ref.active_groups,
                "namaz_times_pkt": engine_ref.namaz_times,
                "welcomer_on": engine_ref.welcomer_on,
                "antiabuse_on": engine_ref.antiabuse_on
            })

        @app.route("/logs", methods=["GET"])
        def logs():
            limit = int(request.args.get("lines", 50))
            if not os.path.exists(engine_ref.log_path):
                return jsonify({"lines": []})
            with open(engine_ref.log_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()[-limit:]
            return jsonify({"lines": [ln.rstrip("\n") for ln in lines]})

        @app.route("/command", methods=["POST"])
        def run_cmd():
            data = request.get_json(silent=True) or {}
            gid = data.get("gid") or (engine_ref.active_groups[0] if engine_ref.active_groups else "web_test")
            text = (data.get("text") or "").strip()
            sender = (data.get("sender") or "WebAdmin").strip()
            if not text:
                return jsonify({"ok": False, "error": "Missing 'text'"}), 400
            ev = {
                "type": "message",
                "id": f"web_{time.time_ns()}",
                "raw_id": str(time.time_ns()),
                "sender": sender,
                "text": text
            }
            engine_ref.handle_event(gid, ev)
            return jsonify({"ok": True, "gid": gid, "text": text})

        def _serve():
            try:
                app.run(host=self.flask_host, port=self.flask_port, debug=False, use_reloader=False)
            except Exception as e:
                self.log(f"⚠️ Flask server error: {str(e)}")

        t = threading.Thread(target=_serve, daemon=True)
        t.start()
        self.log(f"🌐 Flask server listening on http://{self.flask_host}:{self.flask_port}")

    def _init_platform(self):
        if self.platform == "Instagram":
            try:
                from instagrapi import Client
                self.ig_client = Client()
                sid_val = ""
                for item in self.session_token.split(";"):
                    if "sessionid" in item:
                        sid_val = item.split("=", 1)[1].strip()
                if not sid_val:
                    sid_val = self.session_token.strip()
                self.ig_client.login_by_sessionid(sid_val)
                try:
                    self.my_ig_user_id = str(self.ig_client.user_id)
                except Exception:
                    self.my_ig_user_id = None
                self.log("✅ GroupBotEngine active on Instagram.")
            except Exception as e:
                self.log(f"⚠️ Insta init warning: {str(e)}")
        else:
            cookies = {}
            for item in self.session_token.split(";"):
                if "=" in item:
                    k, v = item.strip().split("=", 1)
                    cookies[k] = v
            self.fb_session = requests.Session()
            self.fb_session.cookies.update(cookies)
            self.fb_session.headers.update({
                "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
                "Referer": "https://m.facebook.com/"
            })
            self.log("✅ GroupBotEngine active on Facebook.")

    def normalize_ig_thread_id(self, raw_tid):
        match = re.search(r"/direct/t/([0-9]+)", str(raw_tid))
        if match:
            return int(match.group(1))
        if str(raw_tid).isdigit():
            return int(raw_tid)
        return raw_tid

    def _cache_ig_user(self, user_obj):
        if not user_obj:
            return
        uid_s = str(getattr(user_obj, "pk", "") or getattr(user_obj, "id", ""))
        if not uid_s:
            return
        uname = getattr(user_obj, "username", None) or getattr(user_obj, "full_name", None)
        if uname:
            self.user_name_cache[uid_s] = uname
            self.user_name_cache[str(uname).lower()] = uname
            self.user_id_cache[str(uname).lower()] = uid_s
        pic_url = getattr(user_obj, "profile_pic_url_hd", None) or getattr(user_obj, "profile_pic_url", None)
        if pic_url:
            pic_s = str(pic_url)
            self.user_dp_url_cache[uid_s] = pic_s
            if uname:
                self.user_dp_url_cache[str(uname).lower()] = pic_s

    def resolve_ig_username(self, uid_or_name) -> str:
        key = str(uid_or_name).strip().lstrip("@")
        if key in self.user_name_cache:
            return self.user_name_cache[key]
        if key.lower() in self.user_name_cache:
            return self.user_name_cache[key.lower()]
        if self.ig_client and key.isdigit():
            try:
                info = self.ig_client.user_info(int(key))
                self._cache_ig_user(info)
                return self.user_name_cache.get(key, key)
            except Exception:
                pass
        return key

    def resolve_ig_user_id(self, name_or_id: str, thread_id=None):
        raw = (name_or_id or "").strip()
        mention_match = re.search(r"@([A-Za-z0-9._-]+)", raw)
        key = mention_match.group(1) if mention_match else raw.lstrip("@")
        if not key:
            return None
        if key.isdigit():
            return int(key)
        if key.lower() in self.user_id_cache and str(self.user_id_cache[key.lower()]).isdigit():
            return int(self.user_id_cache[key.lower()])

        if self.ig_client and thread_id:
            try:
                th = self.ig_client.direct_thread(thread_id)
                for u in getattr(th, "users", []) or []:
                    self._cache_ig_user(u)
                    uname = str(getattr(u, "username", "") or "").lower()
                    uid_s = str(getattr(u, "pk", "") or getattr(u, "id", ""))
                    if uname == key.lower() and uid_s.isdigit():
                        return int(uid_s)
            except Exception:
                pass

        if self.ig_client:
            try:
                info = self.ig_client.user_info_by_username(key)
                self._cache_ig_user(info)
                uid_s = self.user_id_cache.get(key.lower())
                if uid_s and str(uid_s).isdigit():
                    return int(uid_s)
            except Exception:
                pass
        return None

    def get_member_dp_image(self, member_ref: str, size=(220, 220)):
        if not PIL_AVAILABLE:
            return None
        key = (member_ref or "").strip().lstrip("@")
        dp_url = self.user_dp_url_cache.get(key) or self.user_dp_url_cache.get(key.lower())

        if not dp_url and self.ig_client and key:
            try:
                if key.isdigit():
                    info = self.ig_client.user_info(int(key))
                else:
                    info = self.ig_client.user_info_by_username(key)
                self._cache_ig_user(info)
                dp_url = self.user_dp_url_cache.get(key) or self.user_dp_url_cache.get(key.lower())
            except Exception as e:
                self.log(f"⚠️ DP lookup fallback for '{key}': {str(e)}")

        if dp_url:
            try:
                r = requests.get(dp_url, timeout=10)
                if r.status_code == 200:
                    dp_img = Image.open(io.BytesIO(r.content)).convert("RGB")
                    return dp_img.resize(size)
            except Exception as e:
                self.log(f"⚠️ DP download failed: {str(e)}")

        fallback = self._draw_gradient_bg(size[0], size[1], (88, 28, 135), (219, 39, 119), (30, 64, 175))
        draw = ImageDraw.Draw(fallback)
        initial = (key[:1] or "?").upper()
        f_big = self._get_font(max(36, size[0] // 3))
        draw.text((size[0] // 2 - 22, size[1] // 2 - 34), initial, fill=(255, 255, 255), font=f_big)
        return fallback

    def discover_all_group_targets(self):
        found = []
        has_explicit_targets = bool((self.extra_target and self.extra_target.upper() != "ALL") or self.cached_uids)

        if self.extra_target and self.extra_target.upper() != "ALL":
            found.append(self.extra_target)
        for u in self.cached_uids:
            if u not in found:
                found.append(u)

        if has_explicit_targets:
            return found

        if self.platform == "Instagram" and self.ig_client:
            try:
                threads = self.ig_client.direct_threads(amount=15)
                for t in threads:
                    for u in getattr(t, "users", []) or []:
                        self._cache_ig_user(u)
                    tid_str = str(t.id)
                    if tid_str not in found:
                        found.append(tid_str)
            except Exception as e:
                self.log(f"⚠️ IG group scan error: {str(e)}")
        elif self.fb_session:
            try:
                res = self.fb_session.get("https://m.facebook.com/messages/", timeout=10)
                if res.status_code == 200:
                    tids = re.findall(r"tids=([0-9]+)", res.text)
                    read_links = re.findall(r"/messages/read/\?tid=([a-zA-Z0-9\._-]+)", res.text)
                    for uid in list(dict.fromkeys(tids + read_links)):
                        if uid not in found:
                            found.append(uid)
            except Exception as e:
                self.log(f"⚠️ FB group scan error: {str(e)}")
        return found

    def ask_ai(self, user_msg: str):
        if not self.ai_api_key:
            return None
        try:
            headers = {
                "Authorization": f"Bearer {self.ai_api_key}",
                "Content-Type": "application/json"
            }
            sys_prompt = self.ai_prompt or "You are DEVI ONFIRE group chat bot. Reply naturally in Roman Urdu/Hindi/English matching the user's vibe. Keep replies crisp and witty."
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_msg}
                ],
                "temperature": 0.85,
                "max_tokens": 140
            }
            res = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15)
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            self.log(f"⚠️ AI Error: {str(e)}")
        return None

    def send_group_msg(self, gid, text: str):
        final_txt = self.fmt(text)
        sent_msg_id = None
        if self.platform == "Instagram" and self.ig_client:
            try:
                thread_id = self.normalize_ig_thread_id(gid)
                resp = self.ig_client.direct_send(final_txt, thread_ids=[thread_id])
                sent_msg_id = getattr(resp, "id", None)
                self.log(f"📤 [IG Group {gid}] Sent: {final_txt}")
                return sent_msg_id
            except Exception as e:
                self.log(f"❌ IG send error ({gid}): {str(e)}")
                return None
        elif self.fb_session:
            try:
                res = self.fb_session.post(
                    "https://m.facebook.com/messages/send/?icm=1&refid=12",
                    data={"body": final_txt, "tids": gid, "send": "Send"}
                )
                if res.status_code == 200:
                    self.log(f"📤 [FB Group {gid}] Sent: {final_txt}")
                    return None
            except Exception as e:
                self.log(f"❌ FB send error ({gid}): {str(e)}")
                return None
        self.log(f"📤 [Bot Reply -> Group {gid}]: {final_txt}")
        return None

    def send_group_image(self, gid, img_path: str, caption: str = ""):
        if not img_path or not os.path.exists(img_path):
            return
        # IG direct_send_photo sirf JPG/JPEG/PNG/WEBP support karta hai
        if img_path.lower().endswith(".gif") and PIL_AVAILABLE:
            try:
                converted_png = os.path.splitext(img_path)[0] + ".png"
                im = Image.open(img_path)
                im.seek(0)
                im.convert("RGB").save(converted_png)
                img_path = converted_png
            except Exception:
                pass

        if self.platform == "Instagram" and self.ig_client:
            try:
                thread_id = self.normalize_ig_thread_id(gid)
                if hasattr(self.ig_client, "direct_send_photo"):
                    self.ig_client.direct_send_photo(img_path, thread_ids=[thread_id])
                    if caption:
                        self.send_group_msg(gid, caption)
                    self.log(f"🖼️ [IG Group {gid}] Sent photo: {img_path}")
                    return
            except Exception as e:
                self.log(f"⚠️ IG photo send fallback ({gid}): {str(e)}")
        self.log(f"🖼️ [Photo Ready -> Group {gid}]: {img_path} | {caption}")

    def send_group_audio(self, gid, audio_path: str, caption: str = ""):
        if not audio_path or not os.path.exists(audio_path):
            return
        if self.platform == "Instagram" and self.ig_client:
            try:
                thread_id = self.normalize_ig_thread_id(gid)
                sent = False
                for fn_name in ["direct_send_audio", "direct_send_file"]:
                    if hasattr(self.ig_client, fn_name):
                        getattr(self.ig_client, fn_name)(audio_path, thread_ids=[thread_id])
                        sent = True
                        break
                if sent:
                    if caption:
                        self.send_group_msg(gid, caption)
                    self.log(f"🎧 [IG Group {gid}] Sent audio: {audio_path}")
                    return
            except Exception as e:
                self.log(f"⚠️ IG audio send fallback ({gid}): {str(e)}")
        self.log(f"🎧 [Audio Ready -> Group {gid}]: {audio_path} | {caption}")

    def _convert_to_mp3_if_needed(self, src_path: str, out_mp3_path: str):
        if not src_path or not os.path.exists(src_path):
            return None
        if src_path.lower().endswith(".mp3"):
            if src_path != out_mp3_path:
                shutil.move(src_path, out_mp3_path)
            return out_mp3_path

        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            try:
                import imageio_ffmpeg
                ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                ffmpeg_bin = None

        if ffmpeg_bin:
            try:
                conv = subprocess.run(
                    [ffmpeg_bin, "-y", "-i", src_path, "-vn", "-ab", "128k", "-ar", "44100", out_mp3_path],
                    capture_output=True,
                    text=True,
                    timeout=90
                )
                if conv.returncode == 0 and os.path.exists(out_mp3_path):
                    try:
                        os.remove(src_path)
                    except Exception:
                        pass
                    return out_mp3_path
            except Exception as e:
                self.log(f"⚠️ mp3 convert error: {str(e)}")
        return None

    def fetch_youtube_song_and_thumb(self, gid, query: str):
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_prefix = os.path.join(self.media_dir, f"yt_song_{safe_gid}")
        target_mp3 = os.path.join(self.media_dir, f"yt_song_{safe_gid}.mp3")

        for old_f in os.listdir(self.media_dir):
            if old_f.startswith(f"yt_song_{safe_gid}"):
                try:
                    os.remove(os.path.join(self.media_dir, old_f))
                except Exception:
                    pass

        base_cmd = None
        if shutil.which("yt-dlp"):
            base_cmd = [shutil.which("yt-dlp")]
        else:
            chk = subprocess.run([sys.executable, "-m", "yt_dlp", "--version"], capture_output=True, text=True)
            if chk.returncode == 0:
                base_cmd = [sys.executable, "-m", "yt_dlp"]

        if not base_cmd:
            return None, None, "yt-dlp install nahi hai (`pip install yt-dlp` karein)."

        search_target = query if query.startswith("http") else f"ytsearch1:{query or 'romantic song'}"
        cmd = base_cmd + [
            "--no-playlist",
            "--write-thumbnail",
            "--convert-thumbnails", "jpg",
            "-x",
            "--audio-format", "mp3",
            "--audio-quality", "128K",
            "-o", f"{out_prefix}.%(ext)s",
            search_target
        ]

        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            raw_audio = None
            thumb_file = None

            for fname in os.listdir(self.media_dir):
                if fname.startswith(f"yt_song_{safe_gid}"):
                    fpath = os.path.join(self.media_dir, fname)
                    low_n = fname.lower()
                    if low_n.endswith((".jpg", ".jpeg", ".webp", ".png")):
                        thumb_file = fpath
                    elif low_n == f"yt_song_{safe_gid}.mp3":
                        return fpath, thumb_file, None
                    elif low_n.endswith((".mp3", ".m4a", ".opus", ".webm", ".ogg", ".aac")):
                        raw_audio = fpath

            mp3_ready = self._convert_to_mp3_if_needed(raw_audio, target_mp3)
            if mp3_ready and os.path.exists(mp3_ready):
                return mp3_ready, thumb_file, None

            return None, thumb_file, "`.mp3` banane ke liye `ffmpeg` ya `imageio-ffmpeg` install karein."
        except Exception as e:
            return None, None, f"YT `.mp3` error: {str(e)}"

    def send_youtube_song(self, gid, query: str):
        song_q = (query or "romantic song").strip()
        self.send_group_msg(gid, f"🔎 YouTube se `.mp3` song aur thumbnail la raha hoon: *{song_q}*...")
        mp3_path, thumb_path, err = self.fetch_youtube_song_and_thumb(gid, song_q)

        if thumb_path:
            self.send_group_image(gid, thumb_path, f"🎬 *YouTube Video Thumbnail:* *{song_q}*")
        if mp3_path and mp3_path.lower().endswith(".mp3"):
            self.send_group_audio(gid, mp3_path, f"🎵 *YouTube MP3:* *{song_q}* 💖")
        else:
            self.send_group_msg(gid, f"⚠️ `.mp3` send nahi ho saka ({err}).")

    def _draw_sparkle(self, draw: ImageDraw.Draw, cx: int, cy: int, radius: int, color):
        pts = []
        for i in range(8):
            ang = i * (math.pi / 4.0)
            r = radius if i % 2 == 0 else max(3, radius // 3)
            px = int(cx + math.cos(ang) * r)
            py = int(cy + math.sin(ang) * r)
            pts.append((px, py))
        draw.polygon(pts, fill=color)

    def build_welcome_media_with_dp(self, gid, member_name: str):
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        style_num = self.welcome_style_idx + 1
        png_path = os.path.join(self.media_dir, f"welcome_s{style_num}_{safe_gid}.png")
        gif_path = os.path.join(self.media_dir, f"welcome_anim_{safe_gid}.gif")
        if not PIL_AVAILABLE:
            return None, None

        c_top, c_mid, c_bot, accent, badge_bg, layout_mode = WELCOME_STYLES[
            self.welcome_style_idx % len(WELCOME_STYLES)
        ]
        self.welcome_style_idx += 1

        try:
            dp_img = self.get_member_dp_image(member_name, size=(235, 235))
            f_welcome = self._get_font(68)
            f_member = self._get_font(38)
            f_sub = self._get_font(28)
            f_tag = self._get_font(22)

            frames = []
            for idx in range(4):
                frame = self._draw_gradient_bg(1020, 560, c_top, c_mid, c_bot)
                draw = ImageDraw.Draw(frame)

                # Pyara double border + corner glow accents
                draw.rectangle([20, 20, 1000, 540], outline=accent, width=7)
                draw.rectangle([36, 36, 984, 524], outline=(255, 255, 255), width=2)

                # Har style ke mutabiq alag layout & decorative shapes
                if layout_mode % 2 == 0:
                    dp_x, dp_y = 74, 146
                    txt_x = 348
                    draw.rounded_rectangle([txt_x, 70, 945, 152], radius=24, fill=badge_bg, outline=accent, width=3)
                else:
                    dp_x, dp_y = 710, 146
                    txt_x = 74
                    draw.rounded_rectangle([txt_x, 70, 675, 152], radius=24, fill=badge_bg, outline=accent, width=3)

                # Pyare sparkles jo har frame mein chamakte hain
                spark_coords = [(58, 62), (962, 62), (58, 498), (962, 498), (510, 48)]
                for s_i, (sx, sy) in enumerate(spark_coords):
                    rad = 14 if (s_i + idx) % 2 == 0 else 9
                    self._draw_sparkle(draw, sx, sy, rad, accent)

                if dp_img:
                    frame.paste(dp_img, (dp_x, dp_y))
                    draw.rectangle(
                        [dp_x - 6, dp_y - 6, dp_x + 241, dp_y + 241],
                        outline=accent,
                        width=6
                    )

                draw.text((txt_x + 22, 76), "WELCOME", fill=accent, font=f_welcome)
                draw.text((txt_x, 184), f"Name: @{member_name}"[:28], fill=(255, 255, 255), font=f_member)
                draw.text((txt_x, 242), "Group mein dil se khush amdeed!", fill=(255, 225, 242), font=f_sub)
                draw.text((txt_x, 298), f"Pyara Style #{style_num} • Enjoy Karein 💖", fill=(180, 248, 255), font=f_sub)
                draw.text((txt_x, 466), "DEVI ONFIRE GROUP BOT • PKT", fill=(254, 240, 138), font=f_tag)

                frames.append(frame)

            frames[0].save(png_path)
            frames[0].save(
                gif_path,
                save_all=True,
                append_images=frames[1:],
                duration=180,
                loop=0
            )
            return png_path, gif_path
        except Exception as e:
            self.log(f"⚠️ Welcome media error: {str(e)}")
            return None, None

    def build_goodbye_card_with_dp(self, gid, member_name: str):
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_path = os.path.join(self.media_dir, f"goodbye_{safe_gid}.png")
        if not PIL_AVAILABLE:
            return None

        try:
            card = self._draw_gradient_bg(1020, 560, (48, 14, 34), (118, 28, 58), (24, 20, 56))
            draw = ImageDraw.Draw(card)
            draw.rectangle([22, 22, 998, 538], outline=(255, 130, 160), width=7)

            f_bye = self._get_font(62)
            f_user = self._get_font(38)
            f_sub = self._get_font(28)
            f_tag = self._get_font(22)

            dp_img = self.get_member_dp_image(member_name, size=(230, 230))
            if dp_img:
                card.paste(dp_img, (75, 150))
                draw.rectangle([70, 145, 310, 385], outline=(255, 130, 160), width=5)

            draw.text((345, 80), "GOOD BYE", fill=(255, 175, 195), font=f_bye)
            draw.text((345, 185), f"@{member_name}"[:28], fill=(255, 255, 255), font=f_user)
            draw.text((345, 250), "Group se alvida, khush raho!", fill=(255, 215, 225), font=f_sub)
            draw.text((345, 305), "Yaadein hamesha saath rahengi ✨", fill=(190, 225, 255), font=f_sub)
            draw.text((345, 462), "DEVI ONFIRE GROUP BOT • PKT", fill=(230, 220, 255), font=f_tag)

            card.save(out_path)
            return out_path
        except Exception as e:
            self.log(f"⚠️ Good bye card error: {str(e)}")
            return None

    def send_50_commands_pic(self, gid):
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_path = os.path.join(self.media_dir, f"cmds50_{safe_gid}.png")
        if not PIL_AVAILABLE:
            self.send_group_msg(gid, "⚠️ Pillow install nahi hai.")
            return

        c_top, c_mid, c_bot, accent, _, _ = WELCOME_STYLES[
            self.cmd50_style_idx % len(WELCOME_STYLES)
        ]
        self.cmd50_style_idx += 1

        try:
            card = self._draw_gradient_bg(1120, 720, c_top, c_mid, c_bot)
            draw = ImageDraw.Draw(card)
            draw.rectangle([20, 20, 1100, 700], outline=accent, width=6)

            f_head = self._get_font(44)
            f_cmd = self._get_font(22)
            f_foot = self._get_font(20)

            draw.text((55, 42), f"50 BOT COMMANDS • STYLE #{self.cmd50_style_idx}", fill=accent, font=f_head)

            cols = 5
            start_x = 55
            start_y = 115
            col_w = 205
            row_h = 52

            for idx, cmd_name in enumerate(COMMANDS_50[:50]):
                c_i = idx % cols
                r_i = idx // cols
                x = start_x + c_i * col_w
                y = start_y + r_i * row_h
                draw.text((x, y), f"{idx + 1}. {cmd_name}", fill=(255, 255, 255), font=f_cmd)

            draw.text((55, 655), f"DEVI ONFIRE GROUP BOT • {self.now_pkt().strftime('%Y-%m-%d %H:%M')} PKT", fill=accent, font=f_foot)
            card.save(out_path)
            self.send_group_image(gid, out_path, "")
        except Exception as e:
            self.log(f"⚠️ 50 commands pic error: {str(e)}")

    def send_namaz_times_pic(self, gid, title_prefix: str = "PAKISTAN NAMAZ TIMES (PKT)"):
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_path = os.path.join(self.media_dir, f"namaz_{safe_gid}.png")
        now_dt = self.now_pkt()

        if PIL_AVAILABLE:
            try:
                card = self._draw_gradient_bg(980, 560, (12, 36, 48), (18, 88, 76), (14, 28, 62))
                draw = ImageDraw.Draw(card)
                draw.rectangle([22, 22, 958, 538], outline=(255, 215, 70), width=7)

                f_head = self._get_font(42)
                f_sub = self._get_font(25)
                f_row = self._get_font(32)
                f_foot = self._get_font(22)

                draw.text((55, 48), title_prefix[:36], fill=(255, 223, 70), font=f_head)
                draw.text((55, 102), f"Date: {now_dt.strftime('%Y-%m-%d')} | Current PKT: {now_dt.strftime('%H:%M')}", fill=(200, 250, 235), font=f_sub)

                y = 165
                for n_name, n_time in self.namaz_times.items():
                    draw.text((75, y), f"• {n_name}", fill=(255, 255, 255), font=f_row)
                    draw.text((520, y), f"{n_time} PKT", fill=(255, 225, 110), font=f_row)
                    y += 52

                draw.text((55, 485), "DEVI ONFIRE GROUP BOT • PAKISTAN STANDARD TIME (UTC+5)", fill=(180, 230, 255), font=f_foot)
                card.save(out_path)
                self.send_group_image(gid, out_path, f"🕌 *{title_prefix}*")
                return
            except Exception as e:
                self.log(f"⚠️ Namaz pic error: {str(e)}")

        lines = "\n".join([f"• *{k}*: {v} PKT" for k, v in self.namaz_times.items()])
        self.send_group_msg(gid, f"🕌 *{title_prefix}*\n{lines}")

    def _build_duo_dp_card(
        self,
        gid,
        filename: str,
        user_a: str,
        user_b: str,
        header_txt: str,
        center_txt: str,
        c_top=(24, 12, 54),
        c_mid=(118, 22, 94),
        c_bot=(22, 46, 98),
        border_col=(255, 215, 0)
    ):
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_path = os.path.join(self.media_dir, f"{filename}_{safe_gid}.png")
        if not PIL_AVAILABLE:
            return None
        try:
            card = self._draw_gradient_bg(1000, 540, c_top, c_mid, c_bot)
            draw = ImageDraw.Draw(card)
            draw.rectangle([24, 24, 976, 516], outline=border_col, width=7)
            draw.rectangle([38, 38, 962, 502], outline=(255, 110, 190), width=2)

            f_title = self._get_font(44)
            f_center = self._get_font(36)
            f_user = self._get_font(28)
            f_foot = self._get_font(22)

            dp_a = self.get_member_dp_image(user_a, size=(210, 210))
            dp_b = self.get_member_dp_image(user_b, size=(210, 210))

            if dp_a:
                card.paste(dp_a, (85, 145))
                draw.rectangle([80, 140, 300, 360], outline=(255, 215, 0), width=5)
            if dp_b:
                card.paste(dp_b, (705, 145))
                draw.rectangle([700, 140, 920, 360], outline=(255, 215, 0), width=5)

            draw.text((325, 62), header_txt[:32], fill=(255, 223, 70), font=f_title)
            draw.text((325, 228), center_txt[:34], fill=(255, 255, 255), font=f_center)
            draw.text((85, 378), f"@{user_a}"[:24], fill=(255, 235, 140), font=f_user)
            draw.text((705, 378), f"@{user_b}"[:24], fill=(255, 235, 140), font=f_user)
            draw.text((85, 455), "DEVI ONFIRE GROUP BOT • PKT", fill=(220, 235, 255), font=f_foot)

            card.save(out_path)
            return out_path
        except Exception as e:
            self.log(f"⚠️ Duo card error ({filename}): {str(e)}")
            return None

    def send_hug_card(self, gid, sender: str, target: str):
        u_from = self.resolve_ig_username(sender)
        u_to = self.resolve_ig_username(target or sender)
        img_path = self._build_duo_dp_card(
            gid,
            "hug",
            u_from,
            u_to,
            "WARM HUG",
            f"@{u_from}  🤗  @{u_to}",
            c_top=(15, 32, 72),
            c_mid=(32, 92, 138),
            c_bot=(18, 24, 58),
            border_col=(125, 235, 255)
        )
        caption = f"🤗 *HUG TIME!* @{u_from} ne @{u_to} ko pyara sa hug diya hai! 💖"
        if img_path:
            self.send_group_image(gid, img_path, caption)
        else:
            self.send_group_msg(gid, caption)

    def send_love_card(self, gid, sender: str, target: str):
        u_from = self.resolve_ig_username(sender)
        u_to = self.resolve_ig_username(target or sender)
        pct = random.randint(50, 100)
        img_path = self._build_duo_dp_card(
            gid,
            "love",
            u_from,
            u_to,
            "LOVE METER",
            f"💖 {pct}% LOVE 💖",
            c_top=(68, 12, 48),
            c_mid=(168, 24, 92),
            c_bot=(48, 14, 72),
            border_col=(255, 105, 180)
        )
        caption = f"💖 *LOVE METER:* @{u_from} + @{u_to} = *{pct}%* ✨"
        if img_path:
            self.send_group_image(gid, img_path, caption)
        else:
            self.send_group_msg(gid, caption)

    def send_married_certificate(self, gid, sender: str, target: str):
        u_from = self.resolve_ig_username(sender)
        u_to = self.resolve_ig_username(target or sender)
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_path = os.path.join(self.media_dir, f"married_{safe_gid}.png")

        if PIL_AVAILABLE:
            try:
                card = self._draw_gradient_bg(1020, 560, (42, 14, 58), (132, 26, 78), (32, 22, 68))
                draw = ImageDraw.Draw(card)
                draw.rectangle([22, 22, 998, 538], outline=(255, 215, 0), width=8)
                draw.rectangle([38, 38, 982, 522], outline=(255, 140, 200), width=3)

                f_head = self._get_font(44)
                f_sub = self._get_font(28)
                f_names = self._get_font(34)
                f_foot = self._get_font(22)

                dp_a = self.get_member_dp_image(u_from, size=(195, 195))
                dp_b = self.get_member_dp_image(u_to, size=(195, 195))

                if dp_a:
                    card.paste(dp_a, (80, 155))
                    draw.rectangle([75, 150, 280, 355], outline=(255, 215, 0), width=5)
                if dp_b:
                    card.paste(dp_b, (745, 155))
                    draw.rectangle([740, 150, 945, 355], outline=(255, 215, 0), width=5)

                draw.text((225, 55), "MARRIED CERTIFICATE", fill=(255, 225, 80), font=f_head)
                draw.text((315, 165), "Official Group Nikah / Shaadi", fill=(255, 240, 250), font=f_sub)
                draw.text((305, 225), f"@{u_from}  💍  @{u_to}"[:34], fill=(255, 215, 0), font=f_names)
                draw.text((315, 285), "Hamesha khush aur saath rahein!", fill=(200, 245, 255), font=f_sub)
                draw.text((80, 380), f"Partner 1: @{u_from}"[:28], fill=(255, 255, 255), font=f_sub)
                draw.text((745, 380), f"Partner 2: @{u_to}"[:28], fill=(255, 255, 255), font=f_sub)
                draw.text((80, 468), f"Issued by DEVI ONFIRE BOT • {self.now_pkt().strftime('%Y-%m-%d')} PKT", fill=(230, 220, 255), font=f_foot)

                card.save(out_path)
                self.send_group_image(
                    gid,
                    out_path,
                    f"💍 *MARRIED CERTIFICATE!* @{u_from} aur @{u_to} ki official shaadi mubarak ho! 🎉💖"
                )
                return
            except Exception as e:
                self.log(f"⚠️ Married certificate error: {str(e)}")

        self.send_group_msg(gid, f"💍 *MARRIED CERTIFICATE:* @{u_from} ❤️ @{u_to} — Mubarak ho! 🎉")

    def send_print_card_and_clipboard(self, gid, text_to_print: str):
        clean_txt = (text_to_print or "Hello Group!").strip()
        copied = self.copy_to_clipboard(clean_txt)
        safe_gid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(gid))
        out_path = os.path.join(self.media_dir, f"print_{safe_gid}.png")

        if PIL_AVAILABLE:
            try:
                img = self._draw_gradient_bg(980, 520, (15, 23, 56), (30, 58, 138), (17, 24, 39))
                draw = ImageDraw.Draw(img)
                draw.rectangle([24, 24, 956, 496], outline=(96, 165, 250), width=6)

                f_head = self._get_font(40)
                f_body = self._get_font(30)
                f_foot = self._get_font(22)

                draw.text((62, 58), "PRINTED TEXT", fill=(147, 197, 253), font=f_head)

                words = clean_txt.split()
                lines = []
                cur = ""
                for w in words:
                    test_line = f"{cur} {w}".strip()
                    if len(test_line) <= 44:
                        cur = test_line
                    else:
                        if cur:
                            lines.append(cur)
                        cur = w
                if cur:
                    lines.append(cur)

                y = 135
                for ln in lines[:7]:
                    draw.text((62, y), ln, fill=(255, 255, 255), font=f_body)
                    y += 42

                clip_status = "Copied to Clipboard ✅" if copied else "Clipboard unavailable"
                draw.text((62, 448), f"DEVI ONFIRE BOT • {clip_status}", fill=(191, 219, 254), font=f_foot)
                img.save(out_path)
                self.send_group_image(
                    gid,
                    out_path,
                    f"🖨️ *Printed:* {clean_txt}\n📋 *Clipboard:* {'Copy ho gaya ✅' if copied else 'Copy nahi ho saka'}"
                )
                return
            except Exception as e:
                self.log(f"⚠️ Print card error: {str(e)}")

        self.send_group_msg(
            gid,
            f"🖨️ *Printed:* {clean_txt}\n📋 *Clipboard:* {'Copy ho gaya ✅' if copied else 'Copy nahi ho saka'}"
        )

    def send_group_notice(self, gid, title: str, detail: str):
        notice_txt = f"📢 *[GROUP CONTROL NOTICE - {title}]*\n{detail}"
        self.send_group_msg(gid, notice_txt)
        self.log(f"📢 [Notice -> Group {gid}] {title}: {detail}")

    def remove_abusive_member(self, gid, member_name: str, reason: str = "Abusive behavior", force_remove: bool = False):
        cleaned = (member_name or "Unknown User").strip().lstrip("@")
        self.banned_users.add(cleaned.lower())

        if not self.bot_is_admin and not force_remove:
            self.send_group_notice(
                gid,
                "ADMIN REQUIRED",
                f"Member: *@{cleaned}* ({reason})\n⚠️ Bot group ka admin nahi hai isliye remove skip kiya gaya."
            )
            return

        removed_live = False
        last_err = ""
        if self.platform == "Instagram" and self.ig_client:
            thread_id = self.normalize_ig_thread_id(gid)
            target_uid = self.resolve_ig_user_id(cleaned, thread_id=thread_id)
            if target_uid and str(target_uid) != str(self.my_ig_user_id):
                for fn_name in [
                    "direct_thread_remove_users",
                    "direct_remove_users",
                    "thread_remove_users",
                    "direct_kick_users"
                ]:
                    fn = getattr(self.ig_client, fn_name, None)
                    if callable(fn):
                        try:
                            fn(thread_id, [target_uid])
                            removed_live = True
                            self.log(f"👢 [IG Group {gid}] Removed user {target_uid} via {fn_name}")
                            break
                        except Exception as e:
                            last_err = str(e)
                            self.log(f"⚠️ {fn_name} failed ({gid}): {last_err[:120]}")

        if removed_live:
            status_note = "Group se remove kar diya gaya hai ✅"
        else:
            detail_err = f" ({last_err[:90]})" if last_err else ""
            status_note = f"Remove try kiya gaya{detail_err} — agar bot admin hai to thread admin settings check karein."
        self.send_group_notice(gid, "KICK / REMOVE", f"Member: *@{cleaned}*\nReason: {reason}\n{status_note}")

    def handle_abuse_warning_and_remove(self, gid, sender: str):
        u_key = (sender or "Dost").strip().lstrip("@").lower()
        current_warns = self.warnings.get(u_key, 0) + 1
        self.warnings[u_key] = current_warns

        if current_warns < MAX_ABUSE_WARNINGS:
            rem_left = MAX_ABUSE_WARNINGS - current_warns
            line = ABUSE_LINES[self.abuse_idx % len(ABUSE_LINES)]
            self.abuse_idx += 1
            self.send_group_msg(
                gid,
                f"⚠️ *ABUSE NOTICE* — *@{sender}* ne abuse word use kiya!\n"
                f"Warning: *{current_warns}/{MAX_ABUSE_WARNINGS}* ({rem_left} warning baqi)\n"
                f"{line}"
            )
        else:
            self.send_group_msg(
                gid,
                f"🚫 *3/3 WARNINGS COMPLETE* — *@{sender}* ne 3 bar abuse kiya hai! Remove action chalaya ja raha hai."
            )
            self.warnings[u_key] = 0
            self.remove_abusive_member(gid, sender, f"{MAX_ABUSE_WARNINGS} abuse warnings complete")

    def apply_group_change_command(self, gid, new_name: str, triggered_by: str = "*groupchange"):
        if not new_name:
            self.send_group_msg(gid, "⚠️ Usage: *groupchange <naya group naam>")
            return
        if self.platform == "Instagram" and self.ig_client:
            try:
                thread_id = self.normalize_ig_thread_id(gid)
                self.ig_client.direct_thread_update_title(thread_id, new_name)
                self.log(f"🏷️ [IG Group {gid}] Name changed via {triggered_by} to: {new_name}")
                self.send_group_notice(gid, "GROUP NAME CHANGED", f"New Group Name: '{new_name}' (via {triggered_by})")
                return
            except Exception as e:
                self.log(f"⚠️ IG name change error ({gid}): {str(e)}")
        self.log(f"🏷️ [{triggered_by}] [Group {gid}] Set Group Name: '{new_name}'")
        self.send_group_notice(gid, "GROUP NAME CHANGED", f"New Group Name: '{new_name}' (via {triggered_by})")

    def change_group_dp(self, gid, dp_ref: str):
        self.log(f"🖼️ [*dp] [Group {gid}] Update Group DP: '{dp_ref}'")
        self.send_group_notice(gid, "GROUP DP UPDATED", f"Group DP update notice ({dp_ref}).")

    def react_to_message(self, gid, raw_msg_id):
        if not self.react_enabled or not raw_msg_id:
            return
        pool = [e for e in REACT_EMOJIS if e != self.last_react_emoji] or REACT_EMOJIS
        chosen = random.choice(pool)
        self.last_react_emoji = chosen

        if self.platform == "Instagram" and self.ig_client and str(raw_msg_id).isdigit():
            try:
                if hasattr(self.ig_client, "direct_send_reaction"):
                    self.ig_client.direct_send_reaction(int(raw_msg_id), chosen)
                    self.log(f"{chosen} [Group {gid}] Reacted '{chosen}' -> msg {raw_msg_id}")
            except Exception:
                pass

    def welcome_new_member(self, gid, member_name: str):
        if not self.welcomer_on:
            return
        display_name = self.resolve_ig_username(member_name) if self.platform == "Instagram" else member_name
        msg = (
            f"🎉 *WELCOME* 🎉\n"
            f"Khush amdeed *@{display_name}*! 💖 Group mein dil se welcome!"
        )
        png_path, _ = self.build_welcome_media_with_dp(gid, display_name)
        if png_path and os.path.exists(png_path):
            self.send_group_image(gid, png_path, msg)
        else:
            self.send_group_msg(gid, msg)

    def goodbye_left_member(self, gid, member_name: str):
        display_name = self.resolve_ig_username(member_name) if self.platform == "Instagram" else member_name
        msg = f"👋 *GOOD BYE* *@{display_name}*! Group se alvida, khush raho! ✨"
        card_path = self.build_goodbye_card_with_dp(gid, display_name)
        if card_path:
            self.send_group_image(gid, card_path, msg)
        else:
            self.send_group_msg(gid, msg)

    def get_next_unique_joke(self) -> str:
        if not self.joke_pool:
            self.joke_pool = JOKES.copy()
            random.shuffle(self.joke_pool)
        return self.joke_pool.pop()

    def send_joke_and_react(self, gid, sender: str, trigger_msg_id=None):
        joke_now = self.get_next_unique_joke()
        sent_id = self.send_group_msg(gid, f"👋 @{sender}, ye lo aapke liye naya joke:\n😂 {joke_now}")
        target_react_id = sent_id or trigger_msg_id
        self.react_to_message(gid, target_react_id)

    def check_periodic_tasks(self):
        if not self.active_groups:
            return
        now_ts = time.time()
        if now_ts - self.last_heartbeat_ts >= 900:
            self.last_heartbeat_ts = now_ts
            pkt_str = self.now_pkt().strftime("%H:%M:%S")
            for gid in self.active_groups:
                self.send_group_msg(
                    gid,
                    f"💓 *BOT ACTIVE NISHANI (15 Min Check)*\nMain 100% active hoon! ⚡ ({pkt_str} PKT)"
                )

        now_dt = self.now_pkt()
        today_str = now_dt.strftime("%Y-%m-%d")
        if today_str != self.last_namaz_date:
            self.last_namaz_date = today_str
            self.sent_namaz_today.clear()

        hm_now = now_dt.strftime("%H:%M")
        for namaz_name, namaz_hm in self.namaz_times.items():
            key = f"{today_str}_{namaz_name}"
            if hm_now == str(namaz_hm).strip() and key not in self.sent_namaz_today:
                self.sent_namaz_today.add(key)
                for gid in self.active_groups:
                    self.send_namaz_times_pic(gid, f"{namaz_name} NAMAZ TIME ({namaz_hm} PKT)")

    @staticmethod
    def get_100_commands_help() -> str:
        return (
            f"⚡ *DEVI BOT COMMANDS* ⚡\n"
            f"Prefix: '{BOT_PREFIX}' | *commands50 (Pic) | *namaz (PKT Pic) | *welcome | *kick | *hug | *print | *love | *married | *song"
        )

    def _contains_abuse(self, text: str) -> bool:
        low = text.lower()
        words = set(re.findall(r"[a-z]+", low))
        return bool(words & ABUSE_WORDS)

    def poll_group_events(self, gid):
        events = []
        if self.platform == "Instagram" and self.ig_client:
            try:
                thread_id = self.normalize_ig_thread_id(gid)
                if not thread_id:
                    return events

                try:
                    th_obj = self.ig_client.direct_thread(thread_id)
                    current_uids = set()
                    for u in getattr(th_obj, "users", []) or []:
                        self._cache_ig_user(u)
                        uid_s = str(getattr(u, "pk", "") or getattr(u, "id", ""))
                        if uid_s:
                            current_uids.add(uid_s)
                    prev_uids = self.known_users_by_gid.get(gid)
                    if prev_uids is None:
                        self.known_users_by_gid[gid] = current_uids
                    else:
                        for au in (current_uids - prev_uids):
                            if au != self.my_ig_user_id:
                                events.append({"type": "member_joined", "id": f"ig_join_{gid}_{au}", "name": au})
                        for lu in (prev_uids - current_uids):
                            if lu != self.my_ig_user_id:
                                events.append({"type": "member_left", "id": f"ig_left_{gid}_{lu}", "name": lu})
                        self.known_users_by_gid[gid] = current_uids
                except Exception:
                    pass

                msgs = self.ig_client.direct_messages(thread_id, amount=5)
                last_seen = self.last_msg_by_gid.get(gid)
                ordered = list(reversed(msgs))

                if last_seen is None:
                    if ordered:
                        self.last_msg_by_gid[gid] = str(ordered[-1].id)
                    return events

                new_batch = []
                after_last = False
                for m in ordered:
                    mid_s = str(m.id)
                    if mid_s == last_seen:
                        after_last = True
                        continue
                    if after_last:
                        new_batch.append(m)

                if new_batch:
                    self.last_msg_by_gid[gid] = str(new_batch[-1].id)
                    for m in new_batch:
                        uid_s = str(getattr(m, "user_id", ""))
                        if self.my_ig_user_id and uid_s == self.my_ig_user_id:
                            continue
                        txt = (getattr(m, "text", None) or "").strip()
                        if not txt:
                            continue
                        is_bot_call = bool(re.search(r"\bbot\b", txt, re.I))
                        is_abuse = self._contains_abuse(txt)
                        if self.only_star_commands and not txt.startswith(BOT_PREFIX) and not is_bot_call and not is_abuse:
                            continue
                        if re.search(r"\b(added|joined)\b", txt, re.I) and len(txt) < 120:
                            m_added = re.findall(r"(?:added|joined(?:\s+the\s+group)?)\s+([A-Za-z0-9_.-]+)", txt, re.I)
                            joined_ref = m_added[-1] if m_added else uid_s
                            events.append({
                                "type": "member_joined",
                                "id": f"ig_sys_join_{gid}_{m.id}",
                                "name": joined_ref
                            })
                        elif re.search(r"\b(left|removed)\b", txt, re.I) and len(txt) < 120:
                            m_left = re.findall(r"([A-Za-z0-9_.-]+)\s+(?:left|removed)", txt, re.I)
                            left_ref = m_left[0] if m_left else uid_s
                            events.append({
                                "type": "member_left",
                                "id": f"ig_sys_left_{gid}_{m.id}",
                                "name": left_ref
                            })
                        else:
                            events.append({
                                "type": "message",
                                "id": f"ig_{gid}_{m.id}",
                                "raw_id": str(m.id),
                                "sender": self.resolve_ig_username(uid_s),
                                "text": txt
                            })
            except Exception as e:
                err_s = str(e)
                if "DNSError" in err_s or "ConnectionError" in err_s or "Failed to resolve" in err_s:
                    self.log(f"⚠️ Network/DNS temporary issue ({gid}), retrying...")
                    time.sleep(3)
                else:
                    self.log(f"⚠️ IG poll error ({gid}): {err_s[:140]}")
        elif self.fb_session:
            try:
                url = f"https://m.facebook.com/messages/read/?tid={gid}" if not str(gid).startswith("http") else str(gid)
                res = self.fb_session.get(url, timeout=10)
                if res.status_code == 200:
                    join_match = re.findall(r"([A-Za-z0-9_\s]+?)\s+(?:added|joined the group)", res.text, re.I)
                    for m_name in join_match:
                        clean_name = re.sub(r"\s+", " ", m_name).strip()
                        if clean_name:
                            events.append({"type": "member_joined", "id": f"join_{gid}_{clean_name}", "name": clean_name})
            except Exception as e:
                self.log(f"⚠️ FB poll error ({gid}): {str(e)[:140]}")
        return events

    def handle_event(self, gid, ev: dict):
        ev_id = ev.get("id")
        if ev_id in self.seen_ids:
            return
        self.seen_ids.add(ev_id)

        ev_type = ev.get("type")

        if ev_type == "member_joined":
            self.welcome_new_member(gid, ev.get("name", "Dost"))
            return

        if ev_type == "member_left":
            self.goodbye_left_member(gid, ev.get("name", "Dost"))
            return

        raw_msg = (ev.get("text") or "").strip()
        if not raw_msg:
            return

        sender = (ev.get("sender") or "Dost").strip()
        raw_msg_id = ev.get("raw_id") or ev_id
        low = raw_msg.lower()

        if self.antiabuse_on and self._contains_abuse(low):
            self.handle_abuse_warning_and_remove(gid, sender)
            return

        if re.search(r"\bbot\b", low):
            self.send_joke_and_react(gid, sender, raw_msg_id)
            return

        if self.only_star_commands and not raw_msg.startswith(BOT_PREFIX):
            return

        if low in ["*help", "help", "*menu", "menu", "*commands", "commands"]:
            self.send_group_msg(gid, self.get_100_commands_help())
            return

        if raw_msg.startswith(BOT_PREFIX):
            cmd_full = raw_msg[len(BOT_PREFIX):].strip()
            parts = cmd_full.split(" ", 1)
            cmd = parts[0].lower() if parts else ""
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd in ["commands50", "50commands", "cmds50"]:
                self.send_50_commands_pic(gid)
            elif cmd == "help":
                self.send_group_msg(gid, self.get_100_commands_help())
            elif cmd in ["groupchange", "gcname", "setgcname"]:
                self.apply_group_change_command(gid, arg, "*groupchange")
            elif cmd in ["dp", "setdp"]:
                self.change_group_dp(gid, arg or "group_dp")
            elif cmd == "pin":
                self.pinned_msg = arg or "Important group notice pinned!"
                self.send_group_notice(gid, "PINNED NOTICE", self.pinned_msg)
            elif cmd == "unpin":
                self.pinned_msg = None
                self.send_group_notice(gid, "UNPINNED", "Pinned notice hata diya gaya hai.")
            elif cmd == "warn":
                u_key = (arg or sender).strip().lstrip("@").lower()
                self.warnings[u_key] = self.warnings.get(u_key, 0) + 1
                self.send_group_notice(gid, "WARNING ISSUED", f"@{arg or sender} ko warning #{self.warnings[u_key]}/{MAX_ABUSE_WARNINGS} di gayi hai! ⚠️")
            elif cmd == "unwarn":
                u_key = (arg or sender).strip().lstrip("@").lower()
                self.warnings[u_key] = max(0, self.warnings.get(u_key, 0) - 1)
                self.send_group_notice(gid, "WARNING REMOVED", f"@{arg or sender} ki warning kam kar di gayi hai. ✅")
            elif cmd in ["kick", "ban"]:
                self.remove_abusive_member(gid, arg or sender, f"{cmd.upper()} command", force_remove=True)
            elif cmd == "unban":
                self.banned_users.discard((arg or "").strip().lstrip("@").lower())
                self.send_group_notice(gid, "UNBAN ACTION", f"@{arg or 'Member'} unban ho gaya hai.")
            elif cmd == "mute":
                self.muted_users.add((arg or sender).strip().lstrip("@").lower())
                self.send_group_notice(gid, "MEMBER MUTED", f"@{arg or sender} mute notice apply kiya gaya.")
            elif cmd == "unmute":
                self.muted_users.discard((arg or sender).strip().lstrip("@").lower())
                self.send_group_notice(gid, "MEMBER UNMUTED", f"@{arg or sender} unmute notice apply kiya gaya.")
            elif cmd == "lock":
                self.group_locked = True
                self.send_group_notice(gid, "GROUP LOCKED", "Group chat lock notice mode mein hai 🔒.")
            elif cmd == "unlock":
                self.group_locked = False
                self.send_group_notice(gid, "GROUP UNLOCKED", "Group chat unlock notice mode mein hai 🔓.")
            elif cmd == "slowmode":
                self.slowmode_sec = int(arg) if arg.isdigit() else 5
                self.send_group_notice(gid, "SLOWMODE NOTICE", f"Slowmode: {self.slowmode_sec}s 🐢")
            elif cmd == "antilink":
                if arg.lower() in ["on", "off"]:
                    self.antilink_on = (arg.lower() == "on")
                self.send_group_notice(gid, "ANTILINK STATUS", f"{'ON ✅' if self.antilink_on else 'OFF ❌'}")
            elif cmd == "antiabuse":
                if arg.lower() in ["on", "off"]:
                    self.antiabuse_on = (arg.lower() == "on")
                self.send_group_notice(gid, "ANTIABUSE STATUS", f"{'ON ✅' if self.antiabuse_on else 'OFF ❌'}")
            elif cmd == "rules":
                self.send_group_msg(gid, "📜 *Group Rules*\n1. Izzat aur pyar se baat karein\n2. 3 abuse warnings par remove\n3. *commands50 ya *help dekhein")
            elif cmd == "info":
                m = self.get_system_metrics()
                self.send_group_msg(
                    gid,
                    f"🤖 *Bot Info*\nPlatform: {self.platform} | Timezone: PKT\nGroup: {gid}\n"
                    f"Admin Mode: {'ON ✅' if self.bot_is_admin else 'OFF ⚠️'}\n"
                    f"RAM: {m.get('ram_mb', 'N/A')} MB | CPU: {m.get('cpu_percent', 'N/A')}%"
                )
            elif cmd == "admins":
                self.send_group_msg(gid, "👑 Group admins active hain.")
            elif cmd in ["poetry", "shayari"]:
                pool = self.custom_lines if self.custom_lines else POETRY_LINES
                self.send_group_msg(gid, f"📜 {pool[self.poetry_idx % len(pool)]}")
                self.poetry_idx += 1
            elif cmd == "shayari2":
                self.send_group_msg(gid, f"🌙 {random.choice(POETRY_LINES)}")
            elif cmd in ["abuse", "gaali"]:
                self.send_group_msg(gid, ABUSE_LINES[self.abuse_idx % len(ABUSE_LINES)])
                self.abuse_idx += 1
            elif cmd == "roast":
                self.send_group_msg(gid, f"🔥 @{arg or sender}: {random.choice(ROASTS)}")
            elif cmd == "joke":
                self.send_joke_and_react(gid, sender, raw_msg_id)
            elif cmd == "quote":
                self.send_group_msg(gid, f"✨ {random.choice(QUOTES)}")
            elif cmd == "fact":
                self.send_group_msg(gid, f"🧠 {random.choice(FACTS)}")
            elif cmd == "love":
                self.send_love_card(gid, sender, arg or sender)
            elif cmd == "married":
                self.send_married_certificate(gid, sender, arg or sender)
            elif cmd == "ship":
                self.send_group_msg(gid, f"💘 Ship Match (*{arg or 'Duo'}*): {random.randint(40, 100)}% 🔥")
            elif cmd == "mood":
                self.send_group_msg(gid, f"😎 Bot Mood: {random.choice(['Full Vibe', 'Chill Mode', 'On Fire', 'Sharp & Active'])}")
            elif cmd == "vibe":
                self.send_group_msg(gid, f"🎶 Group Vibe: {random.choice(['10/10 Zabardast', 'Full Masti', 'Super Active'])}")
            elif cmd == "compliment":
                self.send_group_msg(gid, f"🌸 @{arg or sender}, aapka style waqai bohot acha hai! ✨")
            elif cmd == "slap":
                self.send_group_msg(gid, f"👋 @{arg or sender} ko halka sa fun slap laga! 😂")
            elif cmd == "hug":
                self.send_hug_card(gid, sender, arg or sender)
            elif cmd == "print":
                self.send_print_card_and_clipboard(gid, arg or "Hello")
            elif cmd == "rate":
                self.send_group_msg(gid, f"⭐ Rating for *{arg or 'this'}*: {random.randint(6, 10)}/10")
            elif cmd in ["ai", "ask"]:
                ai_ans = self.ask_ai(arg or "Hello bot!") if self.ai_enabled else None
                self.send_group_msg(gid, ai_ans or f"🤖 @{sender}: *{arg or 'Sawal'}*")
            elif cmd == "translate":
                self.send_group_msg(gid, f"🌐 {arg or 'No text given'}")
            elif cmd == "summary":
                self.send_group_msg(gid, f"📊 Active Groups: {len(self.active_groups)} | Tracked Events: {len(self.seen_ids)}")
            elif cmd == "time":
                self.send_group_msg(gid, f"🕒 PKT Time: {self.now_pkt().strftime('%H:%M:%S')}")
            elif cmd == "date":
                self.send_group_msg(gid, f"📅 PKT Date: {self.now_pkt().strftime('%Y-%m-%d')}")
            elif cmd == "ping":
                self.send_group_msg(gid, "🏓 Pong! Bot online hai ⚡")
            elif cmd == "alive":
                self.send_group_msg(gid, "✅ Bot 100% Alive & Ready!")
            elif cmd == "tagall":
                self.send_group_msg(gid, f"📣 {arg or 'Sab members dhyan dein!'}")
            elif cmd == "poll":
                self.send_group_notice(gid, "GROUP POLL", f"{arg or 'Aaj ka topic kya ho?'}")
            elif cmd == "coin":
                self.send_group_msg(gid, f"🪙 *{random.choice(['Heads', 'Tails'])}*")
            elif cmd == "dice":
                self.send_group_msg(gid, f"🎲 *{random.randint(1, 6)}*")
            elif cmd == "calc":
                try:
                    safe_expr = re.sub(r"[^0-9+\-*/(). ]", "", arg)
                    ans = eval(safe_expr) if safe_expr else "N/A"
                    self.send_group_msg(gid, f"🧮 `{safe_expr}` = *{ans}*")
                except Exception:
                    self.send_group_msg(gid, "⚠️ Example: *calc 25*4")
            elif cmd == "about":
                self.send_group_msg(gid, "🔥 *DEVI ONFIRE Group Bot* — PKT Namaz Pic, Fresh Welcome Pic, 50-Cmds Pic, *kick & Abuse Guard.")
            elif cmd == "song":
                self.send_youtube_song(gid, arg)
            elif cmd == "namaz":
                self.send_namaz_times_pic(gid, "PAKISTAN NAMAZ TIMES (PKT)")
            elif cmd == "setnamaz":
                p_n = arg.split()
                if len(p_n) >= 2:
                    self.namaz_times[p_n[0].capitalize()] = p_n[1]
                    self.send_group_msg(gid, f"✅ *{p_n[0].capitalize()}* PKT set to *{p_n[1]}*")
                else:
                    self.send_group_msg(gid, "⚠️ Usage: *setnamaz Maghrib 17:20")
            elif cmd == "welcome":
                self.welcome_new_member(gid, arg or sender)
            elif cmd == "goodbye":
                self.goodbye_left_member(gid, arg or sender)
            elif cmd == "welcomer":
                if arg.lower() in ["on", "off"]:
                    self.welcomer_on = (arg.lower() == "on")
                self.send_group_msg(gid, f"🎉 Auto-Welcomer: *{'ON ✅' if self.welcomer_on else 'OFF ❌'}*")
            elif cmd == "heartbeat":
                rem = max(0, 900 - int(time.time() - self.last_heartbeat_ts))
                self.send_group_msg(gid, f"💓 Bot Active! Next 15-min check in *{rem}s*.")
            elif cmd == "note":
                p_note = arg.split(" ", 1)
                if len(p_note) == 2:
                    self.notes[p_note[0].lower()] = p_note[1]
                    self.send_group_msg(gid, f"📝 Note saved: *{p_note[0]}*")
                else:
                    self.send_group_msg(gid, "⚠️ Usage: *note <key> <text>")
            elif cmd == "get":
                val = self.notes.get((arg or "").lower())
                self.send_group_msg(gid, f"📌 *{arg}*: {val}" if val else "❌ Note nahi mila.")
            elif cmd == "delnote":
                self.notes.pop((arg or "").lower(), None)
                self.send_group_msg(gid, f"🗑️ Note *{arg}* deleted.")
            elif cmd == "notes":
                self.send_group_msg(gid, f"📚 Notes: {', '.join(self.notes.keys()) or 'None'}")
            elif cmd == "afk":
                self.afk_users[sender.lower()] = arg or "Busy"
                self.send_group_msg(gid, f"💤 @{sender} AFK ({arg or 'Busy'}).")
            elif cmd == "unafk":
                self.afk_users.pop(sender.lower(), None)
                self.send_group_msg(gid, f"👋 @{sender} is back!")
            elif cmd == "todo":
                if arg:
                    self.todos.append(arg)
                    self.send_group_msg(gid, f"✅ Added: {arg}")
                else:
                    self.send_group_msg(gid, "⚠️ Usage: *todo <kaam>")
            elif cmd == "todos":
                txt = "\n".join([f"{i+1}. {t}" for i, t in enumerate(self.todos)]) if self.todos else "Khali hai."
                self.send_group_msg(gid, f"📋 *Todo:*\n{txt}")
            elif cmd == "cleartodos":
                self.todos.clear()
                self.send_group_msg(gid, "🧹 Todo cleared.")
            elif cmd == "warns":
                w_cnt = self.warnings.get((arg or sender).strip().lstrip("@").lower(), 0)
                self.send_group_msg(gid, f"⚠️ @{arg or sender} warns: *{w_cnt}/{MAX_ABUSE_WARNINGS}*")
            elif cmd == "resetwarns":
                self.warnings[(arg or sender).strip().lstrip("@").lower()] = 0
                self.send_group_msg(gid, f"✅ @{arg or sender} warns reset.")
            elif cmd == "say":
                self.send_group_msg(gid, arg or "Hello!")
            elif cmd == "upper":
                self.send_group_msg(gid, (arg or "").upper())
            elif cmd == "lower":
                self.send_group_msg(gid, (arg or "").lower())
            elif cmd == "reverse":
                self.send_group_msg(gid, (arg or "")[::-1])
            elif cmd == "len":
                self.send_group_msg(gid, f"📏 *{len(arg)}* chars")
            elif cmd == "pick":
                opts = [x.strip() for x in arg.split(",") if x.strip()]
                self.send_group_msg(gid, f"🎯 *{random.choice(opts)}*" if opts else "⚠️ Usage: *pick A, B")
            elif cmd == "percent":
                self.send_group_msg(gid, f"📈 *{arg or 'Vibe'}*: *{random.randint(1, 100)}%*")
            elif cmd == "8ball":
                ans_8 = ["Bilkul haan!", "Shayad baad mein.", "100% yaqeenan!", "Koshish jari rakho."]
                self.send_group_msg(gid, f"🎱 _{random.choice(ans_8)}_")
            elif cmd == "dua":
                self.send_group_msg(gid, "🤲 Ya Allah hum sab par apni rehmat farmaye. Ameen!")
            elif cmd == "hadith":
                self.send_group_msg(gid, "📖 Behtareen insaan woh hai jo doosron ko faida de.")
            elif cmd == "ziker":
                self.send_group_msg(gid, "📿 SubhanAllah • Alhamdulillah • Allahu Akbar")
            elif cmd == "goodmorning":
                self.send_group_msg(gid, f"🌅 Subah Bakhair @{arg or sender}! ☀️")
            elif cmd == "goodnight":
                self.send_group_msg(gid, f"🌙 Shab Bakhair @{arg or sender}! ✨")
            elif cmd == "jummah":
                self.send_group_msg(gid, "🕌 Jummah Mubarak! 💖")
            elif cmd == "eid":
                self.send_group_msg(gid, "🎊 Eid Mubarak! ✨")
            elif cmd == "birthday":
                self.send_group_msg(gid, f"🎂 Happy Birthday @{arg or sender}! 🎈")
            elif cmd == "congrats":
                self.send_group_msg(gid, f"🥳 Mubarak ho @{arg or sender}! 🌟")
            elif cmd == "sorry":
                self.send_group_msg(gid, f"🥺 @{arg or sender}, sorry! 💖")
            elif cmd == "thanks":
                self.send_group_msg(gid, f"🙏 Shukriya @{arg or sender}! ✨")
            elif cmd == "miss":
                self.send_group_msg(gid, f"💭 @{arg or sender}, yaad aati hai! 🌸")
            elif cmd == "crush":
                self.send_group_msg(gid, f"😍 Crush Meter for @{arg or sender}: *{random.randint(35, 100)}%*")
            elif cmd == "iq":
                self.send_group_msg(gid, f"🧠 IQ for @{arg or sender}: *{random.randint(85, 155)}*")
            elif cmd == "luck":
                self.send_group_msg(gid, f"🍀 Luck for @{arg or sender}: *{random.randint(40, 100)}%*")
            elif cmd == "hack":
                self.send_group_msg(gid, f"💻 Scanning @{arg or sender}... 100% Friendly! 😄")
            elif cmd == "shipname":
                p_s = arg.split()
                if len(p_s) >= 2:
                    combo = p_s[0][:len(p_s[0])//2 + 1] + p_s[1][len(p_s[1])//2:]
                    self.send_group_msg(gid, f"💞 *{combo.capitalize()}*")
                else:
                    self.send_group_msg(gid, "⚠️ Usage: *shipname Ali Sara")
            elif cmd == "riddle":
                self.send_group_msg(gid, "🧩 Bolti nahi par sab bata deti hai? (Aaina / Kitab)")
            elif cmd == "truth":
                self.send_group_msg(gid, f"truth @{arg or sender}: Aapka secret kya hai? 😉")
            elif cmd == "dare":
                self.send_group_msg(gid, f"🔥 Dare for @{arg or sender}: Agle 5 min shayari mein baat karein!")
            elif cmd == "motivate":
                self.send_group_msg(gid, "🚀 Rukna nahi hai, aage barhte raho!")
            elif cmd == "status":
                m = self.get_system_metrics()
                self.send_group_msg(
                    gid,
                    f"📡 Groups: {len(self.active_groups)} | Events: {len(self.seen_ids)} | "
                    f"RAM: {m.get('ram_mb', 'N/A')}MB | CPU: {m.get('cpu_percent', 'N/A')}%"
                )
            elif cmd == "groups":
                self.send_group_msg(gid, f"🌐 Groups: {', '.join(map(str, self.active_groups)) or 'None'}")
            elif cmd == "uptime":
                m = self.get_system_metrics()
                self.send_group_msg(gid, f"⏱️ Uptime: *{m.get('uptime_sec', 0)}s*")
            elif cmd == "commands":
                self.send_group_msg(gid, "📜 '*commands50' likhein to 50 commands ki pic milegi.")
            else:
                self.send_group_msg(gid, f"❓ Unknown command '*{cmd}*'. '*commands50' likhein.")
            return

        if not self.only_star_commands:
            if "poetry" in low or "shayari" in low:
                pool = self.custom_lines if self.custom_lines else POETRY_LINES
                self.send_group_msg(gid, f"📜 {pool[self.poetry_idx % len(pool)]}")
                self.poetry_idx += 1

    def run_forever(self):
        self.active_groups = self.discover_all_group_targets()
        self.log(f"🌐 Active in {len(self.active_groups)} group(s)/thread(s): {self.active_groups}")

        loop_count = 0
        while True:
            if self.runner_file and not os.path.exists(self.runner_file):
                self.log("⏹️ Group Bot stopped.")
                break

            self.check_periodic_tasks()

            if loop_count > 0 and loop_count % 20 == 0 and not (
                (self.extra_target and self.extra_target.upper() != "ALL") or self.cached_uids
            ):
                updated_groups = self.discover_all_group_targets()
                if len(updated_groups) != len(self.active_groups):
                    self.active_groups = updated_groups
                    self.log(f"🔄 Updated active groups ({len(self.active_groups)}): {self.active_groups}")

            for gid in self.active_groups:
                if self.runner_file and not os.path.exists(self.runner_file):
                    break
                for ev in self.poll_group_events(gid):
                    self.handle_event(gid, ev)

            loop_count += 1
            time.sleep(self.delay)


def main():
    if len(sys.argv) < 2:
        print("Usage: python group_bot_engine.py <config_json_path>")
        sys.exit(1)
    cfg_path = sys.argv[1]
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    engine = GroupBotEngine(cfg)
    engine.run_forever()


if __name__ == "__main__":
    main()
