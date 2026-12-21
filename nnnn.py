import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import requests

JWT_API_BASE = "https://jwt-ob56.onrender.com/token"
REFRESH_INTERVAL_SEC = 7 * 3600
SPLASH_CACHE_TTL = 600
START_PORT = 8083

IST = timezone(timedelta(hours=5, minutes=30))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

PAYLOAD = bytes.fromhex(
    "68 58 A0 D9 86 9B 28 55 1E C8 09 74 00 EF 26 1D"
)

SERVERS = {
    "INDIA": {
        "url": "https://clientbp.freefireind.in/LoginGetSplash",
        "host": "clientbp.freefireind.in",
        "x_ga_sv": "1797688768",
        "uid": "4836173449",
        "password": "RAGHAV_RAGHAV_zgOGY0QG",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "PK": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8535290738",
        "password": "DG_51A532769F53C96E",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "BD": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8535037321",
        "password": "2167AC4912DB850AA63140D2BFBE626BCC9FABF746CC1FAC2FFC49155AD8DDFA",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "INDONESIA": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8535129049",
        "password": "5346CAA401C3E32AF90AF827F058463A098ED2C7666173D079D7C8DF05A64653",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "CIS": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8535099130",
        "password": "1EDE1E4FBDDFCB76723766F651910D0B5448EFF6E30118736651591C83329258",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "EUROPE": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8535063076",
        "password": "c2759450138bab209a63aad7005e3d3c63833a2fe9cfc1c2ddd449de9c40a9af",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "US": {
        "url": "https://client.us.freefiremobile.com/LoginGetSplash",
        "host": "client.us.freefiremobile.com",
        "x_ga_sv": "1797688768",
        "uid": "8532761082",
        "password": "1B40253A790B4F8CB3B55A6545E1582D67854F12AD527BEDD52430B226992907",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "NORTH_AMERICA": {
        "url": "https://client.us.freefiremobile.com/LoginGetSplash",
        "host": "client.us.freefiremobile.com",
        "x_ga_sv": "1797688768",
        "uid": "8534987855",
        "password": "AB45F491AF3C41862952F4CF8EF279040225F151F06B41A028A061E89EB37BA3",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "SG": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8533212178",
        "password": "1321B1B5912BA0390055F07B6ED6D74BAAE1CA4617DDF116CB92C35128FD7F4F",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "VIETNAM": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8332137880",
        "password": "36DFF0A777E2C6D52B22C61C5DD62D05617FF22171328EEEC64BC546F18D07E6",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "THAILAND": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8332089036",
        "password": "D7ED3DCCC8CF7DED5A88EF560EB62D16D35A756BB05F6AF5649082517F8971F3",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
    "MIDDLE_EAST": {
        "url": "https://clientbp.ppmainecoonghj.com/LoginGetSplash",
        "host": "clientbp.ppmainecoonghj.com",
        "x_ga_sv": "1797688768",
        "uid": "8332118195",
        "password": "3895C4E296D2A825F2B86878E2248C2AD292764E7D6E210E9AE71E677E340CD1",
        "release_version": "OB56",
        "payload": PAYLOAD,
    },
}

CDN_BASE = "https://dl.dir.freefiremobile.com/common/"
IMG_EXT_CUT_RE = re.compile(r"(\.(?:png|jpe?g|webp)).*$", re.IGNORECASE)
HAS_IMG_EXT_RE = re.compile(r"\.(?:png|jpe?g|webp)", re.IGNORECASE)
INDIA_LANG_SUFFIX_RE = re.compile(r"([_-])(en|hi)(\.(?:png|jpe?g|webp))$", re.IGNORECASE)

RESPONSE_CACHE = {}
CACHE_LOCK = threading.Lock()
HTTP_SESSION = requests.Session()


def build_headers(cfg, token):
    return {
        "Host": cfg["host"],
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(cfg.get("x_ga_sv") or int(time.time())),
        "Authorization": f"Bearer {token}",
        "X-GA": "v1 1",
        "ReleaseVersion": cfg.get("release_version", "OB56"),
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }


def decode_jwt_exp(token):
    try:
        parts = token.split(".")
        if len(parts) < 2:
            return None
        payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(
            base64.urlsafe_b64decode(payload_b64).decode("utf-8", errors="ignore")
        )
        exp = payload.get("exp")
        return int(exp) if exp is not None else None
    except Exception:
        return None


def parse_token_from_response(resp):
    text = resp.text.strip()
    try:
        data = resp.json()
        if isinstance(data, str) and len(data) > 20:
            return data.replace("Bearer ", "").strip()
        if isinstance(data, dict):
            for key in ("token", "jwt", "access_token", "bearer_token", "data"):
                val = data.get(key)
                if isinstance(val, str) and len(val) > 20:
                    return val.replace("Bearer ", "").strip()
                if isinstance(val, dict):
                    for sub_k in ("token", "jwt", "access_token"):
                        sub_v = val.get(sub_k)
                        if isinstance(sub_v, str) and len(sub_v) > 20:
                            return sub_v.replace("Bearer ", "").strip()
    except Exception:
        pass

    match = re.search(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", text)
    return match.group(0) if match else None


def fetch_fresh_jwt(server_name, cfg, cache_path):
    if not cfg["password"]:
        raise RuntimeError(f"[{server_name}] Password missing.")

    resp = HTTP_SESSION.get(
        JWT_API_BASE,
        params={"uid": cfg["uid"], "password": cfg["password"]},
        timeout=60,
    )
    resp.raise_for_status()

    token = parse_token_from_response(resp)
    if not token:
        raise RuntimeError(f"[{server_name}] JWT token parse nahi ho paya.")

    now = int(time.time())
    exp = decode_jwt_exp(token)

    cache_data = {
        "token": token,
        "fetched_at": now,
        "expires_at": exp if exp else now + REFRESH_INTERVAL_SEC,
    }

    with open(cache_path, "w", encoding="utf-8") as file:
        json.dump(cache_data, file, indent=2)

    return token


def get_jwt_token(server_name, cfg, force_refresh=False):
    cache_path = os.path.join(CACHE_DIR, f"jwt_{server_name.lower()}.json")
    now = int(time.time())

    if not force_refresh and os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as file:
                cache = json.load(file)

            token = cache.get("token", "")
            fetched_at = int(cache.get("fetched_at", 0))
            expires_at = int(cache.get("expires_at", 0))
            age = now - fetched_at

            if (
                token
                and age < REFRESH_INTERVAL_SEC
                and (expires_at == 0 or now < expires_at - 60)
            ):
                return token
        except Exception:
            pass

    return fetch_fresh_jwt(server_name, cfg, cache_path)


def strip_after_img_ext(text_or_url):
    return IMG_EXT_CUT_RE.sub(r"\1", text_or_url.strip())


def clean_single_url(raw_url):
    if not raw_url:
        return None

    url = raw_url.strip()

    if HAS_IMG_EXT_RE.search(url):
        url = strip_after_img_ext(url)
        return url if url.startswith(("http://", "https://")) else None

    second_http = url.find("http", 8)
    if second_http != -1:
        url = url[:second_http]

    url = re.sub(r"[)\]}>,;'\"`]+$", "", url)
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None

    host = parsed.netloc.lower()

    if "youtu.be" in host or "youtube.com" in host:
        query = parse_qs(parsed.query)
        clean_qs = {k: v[0] for k, v in query.items() if k == "v" and v}
        new_query = urlencode(clean_qs)
        clean_path = re.sub(r"[^A-Za-z0-9/_-].*$", "", parsed.path)
        url = urlunparse((parsed.scheme, parsed.netloc, clean_path, "", new_query, ""))
    else:
        clean_path = re.sub(r"[^A-Za-z0-9/._~-]+$", "", parsed.path)
        url = urlunparse((
            parsed.scheme,
            parsed.netloc,
            clean_path,
            parsed.params,
            parsed.query,
            parsed.fragment,
        ))

    return url


def read_varint(buf, pos):
    val = 0
    shift = 0
    n = len(buf)
    while pos < n:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
        if shift > 63:
            break
    return None, pos


def format_ist(ts):
    if not ts:
        return None
    return datetime.fromtimestamp(ts, tz=IST).strftime("%d %b %Y, %I:%M %p IST")


def extract_date_from_filename(url):
    filename = url.split("/")[-1]
    m = re.search(
        r"(?:Splash|Anno|Banner|Event|Board|Wheel|Royale|TopUp|Pass|Update)(\d{2})(\d{2})(?:[A-Z]{2,6})?[_-]",
        filename,
        re.IGNORECASE,
    )
    if not m:
        m = re.search(
            r"(1[0-2]|0[1-9])(0[1-9]|[12]\d|3[01])(?:IND|SG|BD|PK|ID|CIS|EU|NA|US|TH|ME|VN|BR)?[_-]",
            filename,
        )
    if m:
        month, day = int(m.group(1)), int(m.group(2))
        if 1 <= month <= 12 and 1 <= day <= 31:
            now = datetime.now(tz=IST)
            year = now.year
            if now.month >= 11 and month <= 2:
                year += 1
            try:
                return datetime(year, month, day, 4, 0, tzinfo=IST)
            except ValueError:
                pass
    return None


def parse_protobuf_splash_records(raw_bytes):
    records = {}
    n = len(raw_bytes)
    text = raw_bytes.decode("latin1", errors="ignore")
    now_ts = int(time.time())

    for m in re.finditer(r"https?://[^\s\"'<>]+?\.(?:png|jpe?g|webp)", text, re.IGNORECASE):
        clean_u = strip_after_img_ext(m.group(0))
        url_start = m.start()
        url_end = url_start + len(clean_u)

        start_ts = None
        end_ts = None

        scan_pos = url_end
        scan_limit = min(n, url_end + 140)

        while scan_pos < scan_limit:
            tag, next_pos = read_varint(raw_bytes, scan_pos)
            if tag is None:
                break
            field_num = tag >> 3
            wire_type = tag & 0x07

            if field_num == 1 and wire_type == 2:
                break

            if wire_type == 0:
                val, after_val = read_varint(raw_bytes, next_pos)
                if val is None:
                    break
                if field_num == 10 and 1700000000 <= val <= 2000000000:
                    start_ts = val
                elif field_num == 11 and 1700000000 <= val <= 2000000000:
                    end_ts = val
                scan_pos = after_val
                if start_ts and end_ts:
                    break
            elif wire_type == 2:
                length, after_len = read_varint(raw_bytes, next_pos)
                if length is None or length < 0:
                    break
                scan_pos = after_len + length
            else:
                break

        title = None
        before_slice = raw_bytes[max(0, url_start - 95):url_start]
        idx_1a = before_slice.rfind(b"\x1a")
        if idx_1a != -1 and idx_1a + 1 < len(before_slice):
            t_len, t_start = read_varint(before_slice, idx_1a + 1)
            if t_len and 2 <= t_len <= 80 and t_start + t_len <= len(before_slice):
                candidate = before_slice[t_start:t_start + t_len].decode("utf-8", errors="ignore").strip()
                if candidate and all(32 <= ord(c) <= 126 for c in candidate):
                    title = candidate

        start_str = format_ist(start_ts)
        end_str = format_ist(end_ts)

        if not start_str:
            fn_dt = extract_date_from_filename(clean_u)
            if fn_dt:
                start_ts = int(fn_dt.timestamp())
                start_str = fn_dt.strftime("%d %b %Y, %I:%M %p IST")

        if start_ts and start_str:
            if start_ts > now_ts:
                event_status = "Upcoming"
                start_display = f"Upcoming • {start_str}"
            elif end_ts and now_ts > end_ts:
                event_status = "Ended"
                start_display = start_str
            else:
                event_status = "Live"
                start_display = f"Live • {start_str}"
        else:
            event_status = "Unknown"
            start_display = "Not Specified"

        records[clean_u] = {
            "title": title,
            "event_status": event_status,
            "start_timestamp": start_ts,
            "end_timestamp": end_ts,
            "start_time": start_display,
            "end_time": end_str or "Not Specified",
        }

    return records


def expand_india_languages(url):
    match = INDIA_LANG_SUFFIX_RE.search(url)
    if not match:
        return [("default", url)]

    sep, lang, ext = match.group(1), match.group(2).lower(), match.group(3)
    en_url = INDIA_LANG_SUFFIX_RE.sub(f"{sep}en{ext}", url)
    hi_url = INDIA_LANG_SUFFIX_RE.sub(f"{sep}hi{ext}", url)

    if lang == "hi":
        return [("hi", hi_url), ("en", en_url)]
    return [("en", en_url), ("hi", hi_url)]


def extract_clean_data(raw_bytes, server_name=""):
    text = raw_bytes.decode("latin1", errors="ignore")
    is_india = server_name.upper() == "INDIA"
    proto_meta = parse_protobuf_splash_records(raw_bytes)

    image_urls = []
    other_urls = []
    seen_all = set()

    for match in re.finditer(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=-]+", text):
        cleaned = clean_single_url(match.group(0))
        if not cleaned or cleaned in seen_all:
            continue

        if re.search(r"\.(?:png|jpe?g|webp)$", cleaned, re.IGNORECASE):
            variants = expand_india_languages(cleaned) if is_india else [("default", cleaned)]
            for _, var_url in variants:
                if var_url not in seen_all:
                    seen_all.add(var_url)
                    image_urls.append(var_url)
        else:
            seen_all.add(cleaned)
            other_urls.append(cleaned)

    rel_paths = []
    for match in re.finditer(
        r"((?:OB\d+/[A-Za-z0-9_-]{2,6}/|common/)"
        r"[A-Za-z0-9_./-]+\.(?:png|jpe?g|webp))[^\s\"'<>]*",
        text,
        re.IGNORECASE,
    ):
        clean_rel = strip_after_img_ext(match.group(1)).lstrip("/")
        if clean_rel.lower().startswith("common/"):
            full_url = "https://dl.dir.freefiremobile.com/" + clean_rel
        else:
            full_url = CDN_BASE + clean_rel

        variants = expand_india_languages(full_url) if is_india else [("default", full_url)]
        for _, var_url in variants:
            if var_url not in seen_all:
                seen_all.add(var_url)
                rel_paths.append(var_url)

    events = []
    seen_pairs = set()

    for url in image_urls:
        base_en_url = INDIA_LANG_SUFFIX_RE.sub(r"\1en\3", url) if is_india else url
        meta = proto_meta.get(url) or proto_meta.get(base_en_url) or {}

        title = meta.get("title") or url.split("/")[-1]
        lang_match = INDIA_LANG_SUFFIX_RE.search(url)
        lang_tag = lang_match.group(2).lower() if (is_india and lang_match) else None

        pair = (title, url)
        if pair not in seen_pairs:
            seen_pairs.add(pair)
            item = {
                "title": title,
                "url": url,
                "event_status": meta.get("event_status") or "Unknown",
                "start_timestamp": meta.get("start_timestamp"),
                "end_timestamp": meta.get("end_timestamp"),
                "start_time": meta.get("start_time") or "Not Specified",
                "end_time": meta.get("end_time") or "Not Specified",
            }
            if lang_tag:
                item["language"] = lang_tag
            events.append(item)

    all_links = image_urls + rel_paths + other_urls
    result = {
        "total_links": len(all_links),
        "banners": events,
        "cdn_banners": rel_paths,
        "other_links": other_urls,
        "all_links": all_links,
    }
    if is_india:
        result["languages"] = ["en", "hi"]
    return result


def fetch_server_api_data(server_name, cfg, force_refresh=False):
    now = time.time()
    if not force_refresh:
        with CACHE_LOCK:
            cached = RESPONSE_CACHE.get(server_name)
            if cached and (now - cached["ts"] < SPLASH_CACHE_TTL):
                return cached["data"]

    try:
        token = get_jwt_token(server_name, cfg, force_refresh=force_refresh)

        resp = HTTP_SESSION.post(
            cfg["url"],
            headers=build_headers(cfg, token),
            data=cfg["payload"],
            timeout=12,
        )

        if resp.status_code in (401, 403):
            token = get_jwt_token(server_name, cfg, force_refresh=True)
            resp = HTTP_SESSION.post(
                cfg["url"],
                headers=build_headers(cfg, token),
                data=cfg["payload"],
                timeout=12,
            )

        if not resp.ok:
            preview = resp.text[:200] if resp.text else ""
            print(f"[ERR] {server_name} LoginGetSplash HTTP {resp.status_code}: {preview}")
            return {
                "status": "error",
                "server": server_name,
                "http_code": resp.status_code,
                "message": preview,
            }

        extracted = extract_clean_data(resp.content, server_name=server_name)
        result = {
            "status": "success",
            "server": server_name,
            **extracted,
        }

        with CACHE_LOCK:
            RESPONSE_CACHE[server_name] = {"ts": time.time(), "data": result}

        return result

    except Exception as exc:
        print(f"[ERR] {server_name} exception: {exc}")
        return {"status": "error", "server": server_name, "message": str(exc)}


def fetch_all_parallel(force_refresh=False):
    results = {}
    with ThreadPoolExecutor(max_workers=len(SERVERS)) as executor:
        futures = {
            executor.submit(fetch_server_api_data, name, cfg, force_refresh): name
            for name, cfg in SERVERS.items()
        }
        for future in futures:
            name = futures[future]
            results[name] = future.result()
    return results


class ReusableHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def handle_error(self, request, client_address):
        exc_type = sys.exc_info()[0]
        if exc_type in (BrokenPipeError, ConnectionResetError):
            return
        super().handle_error(request, client_address)


class SplashAPIHandler(BaseHTTPRequestHandler):
    def send_json(self, payload, status_code=200):
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "public, max-age=120")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_html_file(self, file_path):
        if not os.path.exists(file_path):
            self.send_json({"status": "error", "message": "index.html not found"}, status_code=404)
            return
        try:
            with open(file_path, "rb") as f:
                html_bytes = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        try:
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/").lower()
        qs = parse_qs(parsed.query)
        force = qs.get("refresh", ["0"])[0] == "1"

        if path in ("", "/index.html"):
            self.send_html_file(os.path.join(BASE_DIR, "index.html"))
            return

        if path in ("/api", "/api/all"):
            data = fetch_all_parallel(force_refresh=force)
            self.send_json({
                "status": "ok",
                "endpoints": [f"/api/{s.lower()}" for s in SERVERS],
                "data": data,
            })
            return

        if path.startswith("/api/"):
            req_server = path.replace("/api/", "").upper()
            if req_server in SERVERS:
                result = fetch_server_api_data(req_server, SERVERS[req_server], force_refresh=force)
                self.send_json(result)
                return

        self.send_json(
            {
                "status": "not_found",
                "website": "/",
                "available_routes": ["/api/all"] + [f"/api/{s.lower()}" for s in SERVERS],
            },
            status_code=404,
        )

    def log_message(self, format, *args):
        print(f"[HIT] {args[0]}")


def open_in_chrome(url):
    if shutil.which("am"):
        try:
            subprocess.run(
                [
                    "am",
                    "start",
                    "-n",
                    "com.android.chrome/com.google.android.apps.chrome.Main",
                    "-a",
                    "android.intent.action.VIEW",
                    "-d",
                    url,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return
        except Exception:
            pass
    if shutil.which("termux-open-url"):
        try:
            subprocess.run(["termux-open-url", url], check=True)
        except Exception:
            pass


def warmup_cache():
    print("Warming up cache for all servers in background...")
    fetch_all_parallel(force_refresh=False)
    print("All servers cached & ready!")


def main():
    port = START_PORT
    server = None

    for p in range(START_PORT, START_PORT + 25):
        try:
            server = ReusableHTTPServer(("0.0.0.0", p), SplashAPIHandler)
            port = p
            break
        except OSError:
            continue

    if not server:
        print("Koi free port nahi mila.")
        return

    web_url = f"http://localhost:{port}/"
    api_url = f"http://localhost:{port}/api/all"

    print("\n====================================================")
    print("  FF SPLASH HUB & API SERVER RUNNING")
    print("====================================================")
    print(f"  Website URL : {web_url}")
    print(f"  All API     : {api_url}")
    print("====================================================\n")

    threading.Thread(target=warmup_cache, daemon=True).start()
    open_in_chrome(web_url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
