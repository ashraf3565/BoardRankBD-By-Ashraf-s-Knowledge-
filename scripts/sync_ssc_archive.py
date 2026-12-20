"""Sync public SSC archive metadata into the lightweight website manifest."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SOURCE_MANIFEST = Path(r"C:\Users\aliah\Downloads\SSC_All_Years_PDFs\MASTER_MANIFEST.json")
OUTPUT_MANIFEST = Path(__file__).resolve().parents[1] / "data" / "archive_manifest.json"
YEARS = list(range(2015, 2027))
COVERAGE_CATEGORIES = ("result_statistics", "rescrutiny_changed_results")
BOARD_NAMES = (
    "Dhaka", "Rajshahi", "Chattogram", "Barishal", "Cumilla", "Jashore",
    "Sylhet", "Dinajpur", "Mymensingh", "Madrasah", "Technical",
)


def content_note(item: dict[str, Any]) -> str:
    filename = Path(item["relative_path"]).name.lower()
    category = item.get("category", "")
    if category == "result_statistics":
        if "2018_result_statistics" in filename:
            return "Five-page official SSC result statistics PDF with tabular board totals and breakdowns."
        if "rajshahi_ssc_2026" in filename:
            return "One-page official SSC 2026 statistics PDF; a compact statistics sheet, not a student result list."
        return "Official aggregate exam result statistics PDF; contains summary tables, not student-level records."
    if category == "rescrutiny_changed_results":
        if "madrasah_dakhil_2020" in filename:
            return "Ten-page Dakhil rescrutiny changed-result list; entries are published result changes, not a general notice."
        return "Official rescrutiny changed-result/list PDF; do not treat it as a complete student results dataset."
    if category == "historical_statistics":
        return "BANBEIS or BBS historical statistical publication; aggregate reference material, not student-level records."
    return "Official notice or scholarship publication; consult the source PDF for its scope."


def board_name(value: str) -> str:
    aliases = {
        "Madrasah (Dakhil)": "Madrasah",
        "BTEB": "Technical",
        "Technical Board": "Technical",
    }
    return aliases.get(value, value)


def item_record(source: dict[str, Any]) -> dict[str, Any]:
    title = Path(source["relative_path"]).stem.replace("_", " ")
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    sha = str(source.get("sha256", ""))
    return {
        "id": f"{slug}-{sha[:10]}",
        "title": title,
        "category": source.get("category", "notices_and_other"),
        "board": board_name(str(source.get("board", "Unknown"))),
        "exam": source.get("exam", ""),
        "year": int(source["year"]) if str(source.get("year", "")).isdigit() else None,
        "bytes": int(source.get("bytes", 0)),
        "sha256": sha,
        "sourceUrl": source.get("source_url", ""),
        "contentNote": content_note(source),
    }


def build_manifest(source_items: list[dict[str, Any]]) -> dict[str, Any]:
    items = [item_record(item) for item in source_items]
    boards = list(BOARD_NAMES)
    for item in items:
        if item["board"] not in boards and item["category"] in COVERAGE_CATEGORIES:
            boards.append(item["board"])

    coverage = []
    for board in boards:
        years_map = {}
        for year in YEARS:
            years_map[str(year)] = {
                category: any(
                    item["board"] == board
                    and item["year"] == year
                    and item["category"] == category
                    for item in items
                )
                for category in COVERAGE_CATEGORIES
            }
        coverage.append({"board": board, "years": years_map})

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "totalDocuments": len(items),
        "totalBytes": sum(item["bytes"] for item in items),
        "coverageMatrix": coverage,
        "items": items,
    }


def main() -> None:
    if not SOURCE_MANIFEST.is_file():
        raise FileNotFoundError(f"Source inventory not found: {SOURCE_MANIFEST}")
    source = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8-sig"))
    if not isinstance(source, list):
        raise ValueError("MASTER_MANIFEST.json must contain an array of document records")
    result = build_manifest(source)
    OUTPUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_MANIFEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {result['totalDocuments']} archive items ({result['totalBytes']:,} bytes) to {OUTPUT_MANIFEST}")


if __name__ == "__main__":
    main()
