"""Read the official reference and benchmark datasets used by the toolkit."""

import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data_sources" / "derived"
RAW = ROOT / "data_sources" / "raw"


def load_control_mappings():
    path = DERIVED / "nist_ransomware_control_mapping.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {
            row["control_id"]: {
                "nist_subcategories": row["nist_subcategories"].split(";"),
                "profile_reference": row["profile_reference"],
            }
            for row in csv.DictReader(handle)
        }


def load_nist_outcomes():
    path = DERIVED / "nist_csf_outcomes.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["subcategory_id"]: row for row in csv.DictReader(handle)}


def load_uk_benchmarks():
    path = DERIVED / "uk_csbs_benchmarks.csv"
    numeric = {
        "business_total",
        "micro",
        "small",
        "medium",
        "large",
        "charity_total",
        "business_respondents",
        "charity_respondents",
    }
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in numeric:
            row[field] = float(row[field])
    return rows


def load_cisa_kev_summary(limit=20):
    path = RAW / "cisa_kev.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    ransomware = [
        item
        for item in catalog["vulnerabilities"]
        if item.get("knownRansomwareCampaignUse") == "Known"
    ]
    ransomware.sort(key=lambda item: item.get("dateAdded", ""), reverse=True)
    vendors = Counter(item.get("vendorProject", "Unknown") for item in ransomware)
    return {
        "title": catalog.get("title"),
        "catalog_version": catalog.get("catalogVersion"),
        "date_released": catalog.get("dateReleased"),
        "total_count": int(catalog.get("count", len(catalog["vulnerabilities"]))),
        "ransomware_count": len(ransomware),
        "recent_ransomware": ransomware[:limit],
        "top_ransomware_vendors": vendors.most_common(10),
    }


def load_source_manifest():
    path = ROOT / "data_sources" / "source_manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))
