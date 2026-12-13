#!/usr/bin/env python3
"""
Ghost Job Detector — Open-source CLI by ZeroGhostJobs (https://zeroghostjobs.com)
Scores a job listing URL and/or description text from 0 (Verified Fresh) to 100 (Likely Ghost Job).
Zero external dependencies (Python 3.9+ stdlib only).
"""

import argparse
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

RULES_PATH = Path(__file__).resolve().parent / "rules.json"


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def parse_ats_url(url: str):
    """Detect if URL is a direct Ashby, Greenhouse, or Lever job URL."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    parts = [p for p in parsed.path.strip("/").split("/") if p]

    if host == "jobs.ashbyhq.com" and len(parts) >= 2:
        return ("ashby", parts[0], parts[1])
    if host in ("boards.greenhouse.io", "job-boards.greenhouse.io") and len(parts) >= 3 and parts[1] == "jobs":
        return ("greenhouse", parts[0], parts[2])
    if host == "jobs.lever.co" and len(parts) >= 2:
        return ("lever", parts[0], parts[1])
    return None


def verify_live_ats(provider: str, slug: str, job_id: str) -> dict:
    """Query public ATS API to check if the role is still open and how old it is."""
    headers = {"User-Agent": "ZeroGhostJobs-GhostDetector/1.0"}
    try:
        if provider == "ashby":
            api = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
            req = urllib.request.Request(api, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8", errors="ignore"))
                for job in data.get("jobs", []):
                    if job.get("id") == job_id or job_id in (job.get("jobUrl") or ""):
                        pub = job.get("publishedAt")
                        age_days = _days_since_iso(pub) if pub else None
                        return {
                            "found": True,
                            "title": job.get("title"),
                            "age_days": age_days,
                            "description": job.get("descriptionPlain") or "",
                        }
                return {"found": False}

        if provider == "greenhouse":
            api = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{job_id}"
            req = urllib.request.Request(api, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as r:
                job = json.loads(r.read().decode("utf-8", errors="ignore"))
                updated = job.get("updated_at")
                age_days = _days_since_iso(updated) if updated else None
                return {
                    "found": True,
                    "title": job.get("title"),
                    "age_days": age_days,
                    "description": re.sub(r"<[^>]+>", " ", job.get("content") or ""),
                }

        if provider == "lever":
            api = f"https://api.lever.co/v0/postings/{slug}/{job_id}?mode=json"
            req = urllib.request.Request(api, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as r:
                job = json.loads(r.read().decode("utf-8", errors="ignore"))
                created_ms = job.get("createdAt")
                age_days = None
                if created_ms:
                    dt = datetime.fromtimestamp(created_ms / 1000.0, tz=timezone.utc)
                    age_days = max(0, (datetime.now(timezone.utc) - dt).days)
                return {
                    "found": True,
                    "title": job.get("text"),
                    "age_days": age_days,
                    "description": job.get("descriptionPlain") or "",
                }
    except Exception as exc:
        return {"found": False, "error": str(exc)}
    return {"found": False}


def _days_since_iso(iso_str: str):
    try:
        cleaned = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, (datetime.now(timezone.utc) - dt).days)
    except Exception:
        return None


def analyze_job(url: str = "", text: str = "", age_days: int = None, live_check: bool = True) -> dict:
    rules = load_rules()
    score = 20  # Neutral baseline
    signals = []
    ats_info = None

    if url:
        host = (urlparse(url).hostname or "").lower()
        if any(host == d or host.endswith("." + d) for d in rules["aggregator_domains"]):
            score += 20
            signals.append({"impact": +20, "reason": f"Hosted on job aggregator ({host}), not a direct company ATS"})
        elif any(host == d or host.endswith("." + d) for d in rules["direct_ats_domains"]):
            score -= 10
            signals.append({"impact": -10, "reason": f"Direct company ATS board ({host})"})

        parsed_ats = parse_ats_url(url)
        if parsed_ats and live_check:
            prov, slug, job_id = parsed_ats
            ats_info = verify_live_ats(prov, slug, job_id)
            if ats_info.get("found"):
                score -= 10
                signals.append({"impact": -10, "reason": f"Live-verified active on {prov.capitalize()} API"})
                if age_days is None and ats_info.get("age_days") is not None:
                    age_days = ats_info["age_days"]
                if not text and ats_info.get("description"):
                    text = ats_info["description"]
            else:
                score += 45
                signals.append({"impact": +45, "reason": f"Listing NOT found on live {prov.capitalize()} API (likely closed/ghost)"})

    if age_days is not None:
        t = rules["thresholds"]
        if age_days <= t["fresh_max_days"]:
            score -= 15
            signals.append({"impact": -15, "reason": f"Fresh posting ({age_days} days old)"})
        elif age_days <= t["caution_max_days"]:
            signals.append({"impact": 0, "reason": f"Moderate age ({age_days} days old)"})
        elif age_days <= t["stale_days"]:
            score += 15
            signals.append({"impact": +15, "reason": f"Aging posting ({age_days} days old)"})
        elif age_days <= t["very_stale_days"]:
            score += 30
            signals.append({"impact": +30, "reason": f"Stale posting ({age_days} days old — high ghost-job risk)"})
        else:
            score += 45
            signals.append({"impact": +45, "reason": f"Very stale posting ({age_days}+ days old — likely evergreen/ghost)"})

    if text:
        for rule in rules["red_flag_phrases"]:
            if re.search(rule["pattern"], text, flags=re.IGNORECASE):
                score += rule["weight"]
                signals.append({"impact": rule["weight"], "reason": rule["reason"]})
        for rule in rules["green_flag_phrases"]:
            if re.search(rule["pattern"], text, flags=re.IGNORECASE):
                score += rule["weight"]
                signals.append({"impact": rule["weight"], "reason": rule["reason"]})

    score = max(0, min(100, score))
    if score <= 25:
        verdict = "VERIFIED_FRESH"
    elif score <= 55:
        verdict = "CAUTION"
    else:
        verdict = "LIKELY_GHOST_JOB"

    return {
        "ghost_risk_score": score,
        "verdict": verdict,
        "age_days": age_days,
        "signals": signals,
        "ats_live_check": ats_info,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Detect ghost jobs using open-source heuristics + live ATS verification (by ZeroGhostJobs.com)"
    )
    parser.add_argument("--url", default="", help="Job posting URL")
    parser.add_argument("--text", default="", help="Job description text")
    parser.add_argument("--file", default="", help="Path to a text file containing job description")
    parser.add_argument("--age-days", type=int, default=None, help="Known posting age in days")
    parser.add_argument("--no-live", action="store_true", help="Skip live ATS API verification")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    text = args.text
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")

    if not args.url and not text and args.age_days is None:
        parser.print_help()
        sys.exit(1)

    result = analyze_job(url=args.url, text=text, age_days=args.age_days, live_check=not args.no_live)

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print(f"\nGhost Risk Score: {result['ghost_risk_score']}/100  [{result['verdict']}]")
    if result["age_days"] is not None:
        print(f"Detected Age:     {result['age_days']} days")
    print("\nSignals:")
    for s in result["signals"]:
        sign = "+" if s["impact"] > 0 else ""
        print(f"  [{sign}{s['impact']:>3}] {s['reason']}")
    print("\nSearch 120,000+ verified direct ATS boards without ghost jobs: https://zeroghostjobs.com\n")


if __name__ == "__main__":
    main()
