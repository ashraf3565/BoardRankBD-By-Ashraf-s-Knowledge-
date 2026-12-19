"""
check_bteb.py — BoardRankBD By Ashraf's Knowledge !!!
------------------------------------------------------------
Politely checks public pages on bteb.gov.bd for newly posted Diploma/Technical
result PDF attachments and downloads unseen PDFs into inbox/auto_bteb/ so that
parse_results.py can process them automatically.

Notes:
- Only scans publicly linked PDF attachments on bteb.gov.bd.
- Does NOT touch or bypass CAPTCHA/security checks on result.bteb.gov.bd or
  educationboardresults.gov.bd.
"""

import hashlib
import json
import os
import re
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FILE = os.path.join(ROOT_DIR, "state", "bteb_seen.json")
DOWNLOAD_DIR = os.path.join(ROOT_DIR, "inbox", "auto_bteb")

SEED_URLS = [
    "https://bteb.gov.bd/",
    "https://bteb.gov.bd/site/view/notices",
]

HEADERS = {
    "User-Agent": "BoardRankBD-AshrafsKnowledge/1.0 (+https://github.com/ashraf3565)"
}

RESULT_KEYWORDS = (
    "result", "diploma", "re-scrutiny", "rescrutiny", "semester",
    "engineering", "textile", "agriculture", "fisheries", "forestry",
    "tourism", "vocational", "probidhan", "ফলাফল", "ডিপ্লোমা", "রেজাল্ট",
)
ALLOWED_HOSTS = ("bteb.gov.bd", "bteb.portal.gov.bd")


def load_seen():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data.get("seen_urls", []))
        except Exception:
            return set()
    return set()


def save_seen(seen_urls):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "seen_urls": sorted(seen_urls),
            },
            f,
            indent=2,
            ensure_ascii=False,
        )


def is_result_relevant(text, href):
    combined = f"{text} {href}".lower()
    return any(k in combined for k in RESULT_KEYWORDS)


def sanitize_filename(name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return f"{name[:-4][:116]}.pdf"


def filename_for_url(url, raw_name):
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]
    stem = os.path.splitext(raw_name)[0]
    return sanitize_filename(f"{stem}_{digest}.pdf")


def is_allowed_bteb_url(url):
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    return (
        parsed.scheme.lower() in ("http", "https")
        and any(hostname == host or hostname.endswith("." + host) for host in ALLOWED_HOSTS)
    )


def get_bteb_response(session, url, **kwargs):
    for _ in range(6):
        if not is_allowed_bteb_url(url):
            raise ValueError(f"Refusing URL outside the BTEB host allowlist: {url}")
        response = session.get(url, allow_redirects=False, **kwargs)
        if not response.is_redirect:
            return response
        location = response.headers.get("Location")
        if not location:
            return response
        url = urljoin(url, location)
    raise requests.TooManyRedirects(f"Too many redirects while requesting {url}")


def load_feed_urls():
    urls = []
    raw = os.getenv("BOARD_FEED_URLS", "").strip()
    if raw:
        if raw.startswith("["):
            try:
                values = json.loads(raw)
                if isinstance(values, list):
                    urls.extend(str(v).strip() for v in values if str(v).strip())
            except json.JSONDecodeError:
                pass
        if not urls:
            urls.extend(part.strip() for part in re.split(r"[,\n;]+", raw) if part.strip())

    config_path = os.path.join(ROOT_DIR, "config", "board_feeds.json")
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            values = config.get("urls", []) if isinstance(config, dict) else config
            if isinstance(values, list):
                urls.extend(str(v).strip() for v in values if str(v).strip())
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[WARN] Could not read public feed config {config_path}: {exc}")

    seen = set()
    return [url for url in urls if not (url in seen or seen.add(url))]


def get_public_response(session, url, **kwargs):
    for _ in range(6):
        parsed = urlparse(url)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"Refusing invalid feed URL: {url}")
        response = session.get(url, allow_redirects=False, **kwargs)
        if not response.is_redirect:
            return response
        location = response.headers.get("Location")
        if not location:
            return response
        url = urljoin(url, location)
    raise requests.TooManyRedirects(f"Too many redirects while requesting {url}")


def sync_public_feeds(session):
    urls = load_feed_urls()
    if not urls:
        print("[INFO] No BOARD_FEED_URLS or config/board_feeds.json public feeds configured.")
        return 0

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    downloaded = 0
    max_bytes = 25 * 1024 * 1024

    for feed_url in urls:
        try:
            response = get_public_response(
                session,
                feed_url,
                headers=HEADERS,
                timeout=45,
                stream=True,
            )
            response.raise_for_status()
            payload = bytearray()
            for chunk in response.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                payload.extend(chunk)
                if len(payload) > max_bytes:
                    raise ValueError("Public feed exceeds 25 MB safety limit")

            content_type = (response.headers.get("Content-Type") or "").lower()
            path = urlparse(feed_url).path.lower()
            if path.endswith(".pdf") or "application/pdf" in content_type or payload.startswith(b"%PDF"):
                suffix = ".pdf"
            elif path.endswith(".json") or "json" in content_type:
                suffix = ".json"
            elif path.endswith(".csv") or "csv" in content_type:
                suffix = ".csv"
            else:
                print(f"[WARN] Skipping unsupported public feed {feed_url}")
                continue

            raw_name = os.path.basename(urlparse(feed_url).path) or f"board_feed_{suffix.lstrip('.')}"
            digest = hashlib.sha256(feed_url.encode("utf-8")).hexdigest()[:10]
            local_name = sanitize_filename(f"{os.path.splitext(raw_name)[0]}_{digest}{suffix}")
            local_path = os.path.join(DOWNLOAD_DIR, local_name)
            with open(local_path, "wb") as f:
                f.write(payload)
            downloaded += 1
            print(f"[OK] Synced public feed {feed_url} -> {local_name} ({len(payload)} bytes)")
        except (requests.RequestException, ValueError, OSError) as exc:
            print(f"[WARN] Failed public feed {feed_url}: {exc}")

        time.sleep(0.5)

    return downloaded


def fetch_html(session, url):
    try:
        resp = get_bteb_response(session, url, headers=HEADERS, timeout=25, verify=True)
        resp.raise_for_status()
        return resp.text
    except (requests.RequestException, ValueError) as exc:
        print(f"[WARN] Could not fetch {url}: {exc}")
        return None


def main():
    print("[INFO] BoardRankBD By Ashraf's Knowledge !!! — Checking bteb.gov.bd for public result PDFs")
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    seen = load_seen()
    new_downloads = 0
    session = requests.Session()

    candidate_pages = list(SEED_URLS)
    visited_pages = set()
    pdf_candidates = []

    while candidate_pages and len(visited_pages) < 12:
        page_url = candidate_pages.pop(0)
        if page_url in visited_pages:
            continue
        visited_pages.add(page_url)

        print(f"[INFO] Scanning {page_url}")
        html = fetch_html(session, page_url)
        if not html:
            continue

        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            text = " ".join(a.get_text(" ", strip=True).split())
            abs_url = urljoin(page_url, href)
            parsed = urlparse(abs_url)

            if not is_allowed_bteb_url(abs_url):
                continue

            lower_path = parsed.path.lower()
            if lower_path.endswith(".pdf"):
                if is_result_relevant(text, abs_url):
                    pdf_candidates.append((abs_url, text))
            elif len(visited_pages) < 8 and any(k in f"{text} {abs_url}".lower() for k in ("result", "notice", "ফলাফল", "নোটিশ")):
                if abs_url not in visited_pages and abs_url not in candidate_pages:
                    candidate_pages.append(abs_url)

        time.sleep(1.0)

    # Deduplicate candidate URLs while keeping order
    dedup = {}
    for url, label in pdf_candidates:
        if url not in dedup:
            dedup[url] = label

    print(f"[INFO] Found {len(dedup)} relevant public PDF link(s).")

    # Cap per-run downloads so one run never floods the repo
    MAX_PER_RUN = 5
    for pdf_url, label in dedup.items():
        if pdf_url in seen:
            continue
        if new_downloads >= MAX_PER_RUN:
            print(f"[INFO] Reached per-run cap ({MAX_PER_RUN}). Remaining PDFs will be fetched next run.")
            break

        raw_name = os.path.basename(urlparse(pdf_url).path) or label or "bteb_result.pdf"
        if not raw_name.lower().startswith("bteb"):
            raw_name = "bteb_" + raw_name
        local_name = filename_for_url(pdf_url, raw_name)
        local_path = os.path.join(DOWNLOAD_DIR, local_name)

        try:
            print(f"[INFO] Downloading {pdf_url} -> {local_name}")
            r = get_bteb_response(session, pdf_url, headers=HEADERS, timeout=45, stream=True)
            r.raise_for_status()
            ctype = (r.headers.get("Content-Type") or "").lower()
            total = 0
            max_bytes = 25 * 1024 * 1024  # 25 MB safety limit for GitHub repo
            chunks = []
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("PDF exceeds 25 MB repo safety limit")
                    chunks.append(chunk)
            payload = b"".join(chunks)
            if "pdf" in ctype or payload.startswith(b"%PDF"):
                with open(local_path, "wb") as f:
                    f.write(payload)
                seen.add(pdf_url)
                new_downloads += 1
                print(f"[OK] Saved {local_name} ({total} bytes)")
            else:
                print(f"[WARN] Skipped non-PDF response at {pdf_url}")
                seen.add(pdf_url)
        except Exception as exc:
            print(f"[WARN] Failed downloading {pdf_url}: {exc}")

        time.sleep(1.0)

    feed_downloads = sync_public_feeds(session)
    save_seen(seen)
    print(f"[DONE] Downloaded {new_downloads} new BTEB PDF(s) and synced {feed_downloads} public feed file(s).")


if __name__ == "__main__":
    main()
