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
    return name[:120]


def fetch_html(session, url):
    try:
        resp = session.get(url, headers=HEADERS, timeout=25, verify=True)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as exc:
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

            if parsed.scheme not in ("http", "https"):
                continue
            if "bteb.gov.bd" not in (parsed.netloc or "").lower() and "bteb.portal.gov.bd" not in (parsed.netloc or "").lower():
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
        local_name = sanitize_filename(raw_name)
        local_path = os.path.join(DOWNLOAD_DIR, local_name)

        try:
            print(f"[INFO] Downloading {pdf_url} -> {local_name}")
            r = session.get(pdf_url, headers=HEADERS, timeout=45, stream=True)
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

    save_seen(seen)
    print(f"[DONE] Downloaded {new_downloads} new BTEB PDF(s).")


if __name__ == "__main__":
    main()
