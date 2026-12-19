"""
parse_results.py — BoardRankBD By Ashraf's Knowledge !!!
---------------------------------------------------------------
Converts public result files placed in inbox/ (CSV, JSON, or PDF) into clean,
ranked JSON datasets under data/boards/ and data/bteb/, then rebuilds
data/manifest.json automatically.

Supports:
- CSV files with flexible header aliases (roll, reg_no, name, father_name,
  mother_name, institute, eiin, board, exam, year, group, gpa, total_marks,
  status, referred_subjects, semester, regulation).
- JSON files (array of records or {"meta": {...}, "records": [...]}).
- PDF files containing:
  * BTEB Diploma patterns: e.g. 612345 (3.45) and 612346 { 65711(T), 65712(P) }
  * General Board sheet patterns: e.g. 110115[5.00] or 110116[F]
"""

import csv
import hashlib
import json
import os
import re
import time
from collections import defaultdict

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX_DIR = os.path.join(ROOT_DIR, "inbox")
DATA_DIR = os.path.join(ROOT_DIR, "data")
BOARDS_DIR = os.path.join(DATA_DIR, "boards")
BTEB_DIR = os.path.join(DATA_DIR, "bteb")
STATE_FILE = os.path.join(ROOT_DIR, "state", "processed.json")
MANIFEST_FILE = os.path.join(DATA_DIR, "manifest.json")
BRAND_NAME = "Ashraf's Knowledge !!!"
POWERED_BY = "BoardRankBD By Ashraf's Knowledge !!!"

BOARDS_LIST = [
    "dhaka", "chattogram", "chittagong", "rajshahi", "cumilla", "comilla",
    "sylhet", "jessore", "jashore", "barishal", "barisal", "dinajpur",
    "mymensingh", "madrasah", "technical",
]

HEADER_MAP = {
    "roll": "roll", "roll_no": "roll", "roll_number": "roll", "roll number": "roll", "rollno": "roll", "student roll": "roll",
    "reg": "regNo", "reg_no": "regNo", "reg_number": "regNo", "regno": "regNo", "registration": "regNo",
    "registration_no": "regNo", "registration number": "regNo",
    "name": "name", "student_name": "name", "student name": "name", "full name": "name",
    "father": "fatherName", "father_name": "fatherName", "fathers_name": "fatherName",
    "father's name": "fatherName", "fathers name": "fatherName", "father name": "fatherName",
    "mother": "motherName", "mother_name": "motherName", "mothers_name": "motherName",
    "mother's name": "motherName", "mothers name": "motherName", "mother name": "motherName",
    "institute": "institute", "school": "institute", "college": "institute",
    "institute_name": "institute", "institute name": "institute", "institution": "institute",
    "school_name": "institute", "college_name": "institute",
    "eiin": "eiin", "inst_code": "eiin", "institute_code": "eiin", "code": "eiin",
    "board": "board", "education_board": "board",
    "exam": "exam", "exam_name": "exam", "curriculum": "exam",
    "year": "year", "exam_year": "year", "passing_year": "year",
    "group": "group", "stream": "group", "department": "group", "technology": "group", "dept": "group",
    "gpa": "gpa", "cgpa": "gpa", "result_gpa": "gpa", "point": "gpa",
    "marks": "totalMarks", "total_marks": "totalMarks", "total marks": "totalMarks", "score": "totalMarks",
    "status": "status", "result": "status",
    "referred": "referredSubjects", "referred_subjects": "referredSubjects",
    "ref_subjects": "referredSubjects", "failed_subjects": "referredSubjects",
    "semester": "semester", "sem": "semester",
    "regulation": "regulation", "probidhan": "regulation",
    "district": "district", "zila": "district",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_processed():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_processed(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def normalize_board(name):
    b = (name or "").strip().lower()
    if b in ("chittagong", "ctg"):
        return "Chattogram"
    if b in ("comilla",):
        return "Cumilla"
    if b in ("jessore",):
        return "Jashore"
    if b in ("barisal",):
        return "Barishal"
    if b == "bteb" or "technical" in b:
        return "BTEB"
    return name.strip().title() if name else "General"


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80] or "dataset"


def infer_meta_from_filename(filename):
    base = os.path.splitext(os.path.basename(filename))[0].lower()
    is_bteb = any(k in base for k in ("bteb", "diploma", "polytechnic", "probidhan", "semester", "sem"))
    year_m = re.search(r"\b(20\d{2})\b", base)
    year = int(year_m.group(1)) if year_m else int(time.strftime("%Y"))
    board = "BTEB" if is_bteb else "Chattogram"
    if not is_bteb:
        for b in BOARDS_LIST:
            if b in base:
                board = normalize_board(b)
                break
    exam = "Diploma in Engineering" if is_bteb else ("HSC" if "hsc" in base else "SSC")
    sem_m = re.search(r"(\d)(?:st|nd|rd|th)?[-_\s]*sem", base) or re.search(r"\b([1-8])(?:st|nd|rd|th)\b", base)
    semester = f"{sem_m.group(1)}th Semester" if sem_m else ""
    if semester.startswith("1th"): semester = "1st Semester"
    if semester.startswith("2th"): semester = "2nd Semester"
    if semester.startswith("3th"): semester = "3rd Semester"
    reg_m = re.search(r"(?:reg|probidhan)[-_\s]*(20\d{2})", base)
    regulation = reg_m.group(1) if reg_m else ("2022" if is_bteb else "")
    title_clean = re.sub(r"[_-]+", " ", os.path.splitext(os.path.basename(filename))[0]).strip().title()
    return {
        "mode": "bteb" if is_bteb else "general",
        "board": board,
        "exam": exam,
        "year": year,
        "semester": semester,
        "regulation": regulation,
        "title": title_clean,
    }


def parse_float(val):
    if val is None or val == "":
        return None
    s = str(val).strip()
    m = re.search(r"\d+(?:\.\d+)?", s)
    if not m:
        return None
    try:
        return round(float(m.group(0)), 2)
    except ValueError:
        return None


def parse_int(val):
    if val is None or val == "":
        return None
    m = re.search(r"\d+", str(val).strip())
    return int(m.group(0)) if m else None


def normalize_record(raw, default_meta):
    rec = {}
    for k, v in raw.items():
        if k is None:
            continue
        norm_k = HEADER_MAP.get(str(k).strip().lower(), str(k).strip())
        if isinstance(v, str):
            v = v.strip()
        rec[norm_k] = v

    roll = str(rec.get("roll", "")).strip()
    if not roll:
        return None

    mode = default_meta["mode"]
    gpa = parse_float(rec.get("gpa"))
    max_scale = 4.0 if mode == "bteb" else 5.0
    if gpa is not None and gpa > max_scale:
        gpa = max_scale

    referred_raw = rec.get("referredSubjects", "")
    if isinstance(referred_raw, list):
        referred = [str(x).strip() for x in referred_raw if str(x).strip()]
    elif isinstance(referred_raw, str) and referred_raw.strip():
        referred = [x.strip() for x in re.split(r"[,;|]+", referred_raw) if x.strip()]
    else:
        referred = []

    raw_status = str(rec.get("status", "")).strip().lower()
    if raw_status in ("pass", "passed", "p"):
        status = "Passed"
    elif raw_status in ("ref", "referred"):
        status = "Referred"
    elif raw_status in ("fail", "failed", "f", "absent", "expelled"):
        status = raw_status.title()
    elif referred:
        status = "Referred"
    elif gpa is not None and gpa > 0:
        status = "Passed"
    else:
        status = "Failed" if mode == "general" else "Referred"

    if status in ("Failed", "Referred") and gpa is None:
        gpa = 0.0

    board = normalize_board(rec.get("board") or default_meta["board"])
    exam = str(rec.get("exam") or default_meta["exam"]).strip()
    year = parse_int(rec.get("year")) or default_meta["year"]
    semester = str(rec.get("semester") or default_meta["semester"]).strip()
    regulation = str(rec.get("regulation") or default_meta["regulation"]).strip()

    out = {
        "roll": roll,
        "regNo": str(rec.get("regNo", "")).strip(),
        "name": str(rec.get("name", "")).strip(),
        "fatherName": str(rec.get("fatherName", "")).strip(),
        "motherName": str(rec.get("motherName", "")).strip(),
        "institute": str(rec.get("institute", "")).strip() or "Unknown Institute",
        "eiin": str(rec.get("eiin", "")).strip(),
        "district": str(rec.get("district", "")).strip(),
        "board": board,
        "exam": exam,
        "year": year,
        "group": str(rec.get("group", "")).strip() or ("Engineering" if mode == "bteb" else "General"),
        "gpa": gpa if gpa is not None else 0.0,
        "totalMarks": parse_int(rec.get("totalMarks")),
        "status": status,
    }
    if mode == "bteb":
        out["semester"] = semester or "N/A"
        out["regulation"] = regulation or "2022"
        out["referredSubjects"] = referred
    elif referred:
        out["referredSubjects"] = referred

    if isinstance(rec.get("subjects"), list):
        out["subjects"] = rec["subjects"]

    return out


def parse_csv_file(path, meta):
    records = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            item = normalize_record(row, meta)
            if item:
                records.append(item)
    return records


def parse_json_file(path, meta):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        in_meta = data.get("meta", {})
        if isinstance(in_meta, dict):
            meta = {**meta, **{k: v for k, v in in_meta.items() if v}}
        raw_list = data.get("records", [])
    elif isinstance(data, list):
        raw_list = data
    else:
        raw_list = []
    records = []
    for row in raw_list:
        if isinstance(row, dict):
            item = normalize_record(row, meta)
            if item:
                records.append(item)
    return records, meta


def parse_pdf_text(text, meta):
    """
    Extracts structured records from common Bangladesh Board / BTEB public PDF text.
    """
    meta = dict(meta)
    records = []
    seen_rolls = set()
    current_inst = "Unknown Institute"
    current_eiin = ""

    # Detect BTEB automatically if text contains diploma terms or referred curly-brace syntax
    if re.search(r"bteb|diploma in engineering|probidhan|referred|\{\s*\d{4,5}", text, re.I):
        meta["mode"] = "bteb"
        meta["board"] = "BTEB"
        if "Diploma" not in meta["exam"]:
            meta["exam"] = "Diploma in Engineering"

    for line in text.splitlines():
        clean = " ".join(line.split())
        if not clean:
            continue

        # Detect institute header patterns:
        # e.g. "EIIN: 104523  Chattogram Collegiate School" or "50123 - Dhaka Polytechnic Institute"
        eiin_m = re.search(r"EIIN\s*[:\-]?\s*(\d{5,6})\s*[-:,]?\s*(.+)", clean, re.I)
        if eiin_m:
            current_eiin = eiin_m.group(1).strip()
            candidate = re.sub(r"\s{2,}.*", "", eiin_m.group(2)).strip(" -:|,")
            if len(candidate) >= 3:
                current_inst = candidate
            continue

        inst_m = re.match(r"^(\d{5})\s*[-–:]\s*([A-Za-z][A-Za-z0-9\s.,&'()-]{4,})$", clean)
        if inst_m and ("polytechnic" in clean.lower() or "institute" in clean.lower() or "school" in clean.lower() or "college" in clean.lower()):
            current_eiin = inst_m.group(1).strip()
            current_inst = inst_m.group(2).strip()
            continue

        # Pattern 1: BTEB referred -> 612345 { 65711(T), 65712(P) }
        for m in re.finditer(r"\b(\d{6})\s*\{([^}]+)\}", clean):
            roll = m.group(1)
            refs = [x.strip() for x in re.split(r"[,;\s]+", m.group(2).strip()) if x.strip()]
            if roll not in seen_rolls:
                seen_rolls.add(roll)
                records.append(normalize_record({
                    "roll": roll,
                    "institute": current_inst,
                    "eiin": current_eiin,
                    "gpa": 0.0,
                    "status": "Referred",
                    "referredSubjects": refs,
                }, meta))

        # Pattern 2: Passed with GPA in () or [] -> 110115[5.00] or 612345 (3.75) or 110116[F]
        for m in re.finditer(r"\b(\d{6})\s*[\[(]\s*([0-5]\.\d{1,2}|F|FAIL|ABS|EXP)\s*[\])]", clean, re.I):
            roll = m.group(1)
            val = m.group(2).upper()
            if roll in seen_rolls:
                continue
            seen_rolls.add(roll)
            if val in ("F", "FAIL", "ABS", "EXP"):
                status = "Failed" if val in ("F", "FAIL") else ("Absent" if val == "ABS" else "Expelled")
                gpa = 0.0
            else:
                status = "Passed"
                gpa = float(val)
            records.append(normalize_record({
                "roll": roll,
                "institute": current_inst,
                "eiin": current_eiin,
                "gpa": gpa,
                "status": status,
            }, meta))

    return [r for r in records if r], meta


def parse_pdf_file(path, meta):
    from pypdf import PdfReader
    reader = PdfReader(path)
    chunks = []
    for page in reader.pages:
        try:
            chunks.append(page.extract_text() or "")
        except Exception:
            continue
    return parse_pdf_text("\n".join(chunks), meta)


def compute_ranks_and_summary(records, mode):
    # Deduplicate by roll + board + exam + semester + year
    dedup = {}
    for r in records:
        key = (
            r["roll"],
            r.get("board", ""),
            r.get("exam", ""),
            r.get("year", ""),
            r.get("semester", ""),
        )
        existing = dedup.get(key)
        if existing is None or (len(r.get("name", "")) > len(existing.get("name", ""))):
            dedup[key] = r
    records = list(dedup.values())

    records.sort(key=lambda x: (
        0 if x.get("status") == "Passed" else 1,
        -(x.get("gpa") or 0.0),
        -(x.get("totalMarks") or -1),
        str(x.get("roll", "")),
    ))

    for idx, rec in enumerate(records, start=1):
        rec["rank"] = idx

    total = len(records)
    passed = sum(1 for r in records if r.get("status") == "Passed")
    top_threshold = 4.0 if mode == "bteb" else 5.0
    top_count = sum(1 for r in records if r.get("status") == "Passed" and (r.get("gpa") or 0) >= top_threshold)
    institutes = {r.get("eiin") or r.get("institute") for r in records if r.get("institute")}
    pass_rate = round((passed / total) * 100, 2) if total else 0.0

    summary = {
        "total": total,
        "passed": passed,
        "failedOrReferred": total - passed,
        "topScoreCount": top_count,
        "topScoreLabel": "CGPA 4.00" if mode == "bteb" else "GPA 5.00",
        "passRate": pass_rate,
        "institutes": len(institutes),
    }
    return records, summary


def write_dataset(records, meta, slug):
    mode = meta["mode"]
    groups = [(meta["board"], records)]

    if mode != "bteb":
        by_board = defaultdict(list)
        for record in records:
            by_board[normalize_board(record.get("board") or meta["board"])].append(record)
        groups = sorted(by_board.items(), key=lambda item: item[0].lower())

    for board_name, board_records in groups:
        board_records, summary = compute_ranks_and_summary(board_records, mode)
        target_dir = BTEB_DIR if mode == "bteb" else BOARDS_DIR
        os.makedirs(target_dir, exist_ok=True)
        shard_slug = slugify(f"{slug}-{normalize_board(board_name).lower()}") if mode != "bteb" else slug
        out_path = os.path.join(target_dir, f"{shard_slug}.json")
        rel_path = os.path.relpath(out_path, ROOT_DIR).replace("\\", "/")

        payload = {
            "meta": {
                "brand": BRAND_NAME,
                "poweredBy": POWERED_BY,
                "id": shard_slug,
                "title": meta.get("title") or slug.replace("-", " ").title(),
                "mode": mode,
                "board": board_name,
                "exam": meta["exam"],
                "year": meta["year"],
                "semester": meta.get("semester", ""),
                "regulation": meta.get("regulation", ""),
                "isDemo": bool(meta.get("isDemo", False)),
                "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "summary": summary,
            },
            "records": board_records,
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        print(f"[OK] Wrote {rel_path} ({summary['total']} records, pass rate {summary['passRate']}%)")


def rebuild_manifest():
    datasets = []
    for folder in (BOARDS_DIR, BTEB_DIR):
        if not os.path.exists(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            if not fname.endswith(".json"):
                continue
            full = os.path.join(folder, fname)
            rel = os.path.relpath(full, ROOT_DIR).replace("\\", "/")
            try:
                with open(full, "r", encoding="utf-8") as f:
                    obj = json.load(f)
                m = obj.get("meta", {})
                if not m:
                    continue
                datasets.append({
                    "id": m.get("id", os.path.splitext(fname)[0]),
                    "title": m.get("title", fname),
                    "mode": m.get("mode", "general"),
                    "board": m.get("board", "General"),
                    "exam": m.get("exam", ""),
                    "year": m.get("year", 2026),
                    "semester": m.get("semester", ""),
                    "regulation": m.get("regulation", ""),
                    "isDemo": bool(m.get("isDemo", False)),
                    "file": rel,
                    "updatedAt": m.get("updatedAt", ""),
                    "summary": m.get("summary", {}),
                })
            except Exception as exc:
                print(f"[WARN] Skipping invalid JSON {rel}: {exc}")

    # Real datasets first, newest year first
    datasets.sort(key=lambda d: (1 if d["isDemo"] else 0, -(int(d.get("year") or 0)), d["title"]))

    manifest = {
        "brand": BRAND_NAME,
        "poweredBy": POWERED_BY,
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "totalDatasets": len(datasets),
        "datasets": datasets,
    }
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"[OK] Rebuilt data/manifest.json ({len(datasets)} dataset(s)).")


def main():
    print(f"[INFO] {POWERED_BY} — Rebuilding rankings & manifest")
    os.makedirs(INBOX_DIR, exist_ok=True)
    processed = load_processed()
    changes = 0

    for root, _, files in os.walk(INBOX_DIR):
        for fname in sorted(files):
            lower = fname.lower()
            if lower in ("readme.txt", "sample_template.csv") or lower.startswith("."):
                continue
            if not lower.endswith((".csv", ".json", ".pdf")):
                continue

            full_path = os.path.join(root, fname)
            rel_path = os.path.relpath(full_path, ROOT_DIR).replace("\\", "/")
            digest = sha256_file(full_path)

            if processed.get(rel_path) == digest:
                print(f"[SKIP] Already processed: {rel_path}")
                continue

            meta = infer_meta_from_filename(fname)
            print(f"[INFO] Processing {rel_path} (detected mode={meta['mode']})")

            try:
                if lower.endswith(".csv"):
                    recs = parse_csv_file(full_path, meta)
                elif lower.endswith(".json"):
                    recs, meta = parse_json_file(full_path, meta)
                else:
                    recs, meta = parse_pdf_file(full_path, meta)

                if not recs:
                    print(f"[WARN] No student rows extracted from {rel_path}. Check file format/columns.")
                else:
                    slug = slugify(os.path.splitext(fname)[0])
                    write_dataset(recs, meta, slug)
                    changes += 1

                processed[rel_path] = digest
            except Exception as exc:
                print(f"[ERROR] Failed processing {rel_path}: {exc}")

    save_processed(processed)
    rebuild_manifest()
    print(f"[DONE] Processed {changes} new/updated dataset file(s).")


if __name__ == "__main__":
    main()
