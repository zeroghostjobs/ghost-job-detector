# 🕵️ Ghost Job Detector

> **Stop wasting hours applying to fake, stale, or evergreen job listings.**  
> An open-source, zero-dependency Python CLI & heuristic ruleset that scores any job posting from **0 (Verified Fresh)** to **100 (Likely Ghost Job)** — with live ATS verification for Ashby, Greenhouse, and Lever.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg?style=flat-square)]()
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0-brightgreen.svg?style=flat-square)]()

Built by **[ZeroGhostJobs.com](https://zeroghostjobs.com)** — an AI-powered job search engine indexing **120,000+ direct company ATS boards** with automated ghost-job filtering.

---

## Why Ghost Jobs Happen

Studies estimate **20%–40% of job postings on major aggregators** are "ghost jobs":
- Left open months after the role was filled or frozen
- Reposted automatically every 14–30 days to look fresh
- Evergreen "talent pipeline" roles with no active headcount
- Third-party recruiting agency resume-harvesting posts

## How It Works

`ghost_detector.py` evaluates 4 signal layers:

| Signal Layer | What It Checks | Impact |
| :--- | :--- | :---: |
| **Source Verification** | Direct company ATS (`Ashby`, `Greenhouse`, `Lever`, etc.) vs. aggregator (`LinkedIn`, `Indeed`, etc.) | `-10` to `+20` |
| **Live ATS API Check** | Queries the company's live public ATS API to verify the posting actually still exists | `-10` or `+45` |
| **Posting Age** | Fresh (≤14d) vs. Aging (31–45d) vs. Stale (46–90d+) | `-15` to `+45` |
| **Copy Heuristics** | Red flags (*evergreen*, *talent pool*, *reposted*, *confidential client*) vs. green flags (*salary range*, *reporting line*, *interview steps*) | `-30` to `+95` |

## Quick Start

**Option 1 — One-line install (no dependencies, Python 3.9+):**

```bash
# Run directly with uvx
uvx --from git+https://github.com/zeroghostjobs/ghost-job-detector.git ghost-job-detector --url "https://jobs.ashbyhq.com/linear/<job-id>"

# Or install globally via pip
pip install git+https://github.com/zeroghostjobs/ghost-job-detector.git
ghost-job-detector --url "https://jobs.ashbyhq.com/linear/<job-id>"
```

**Option 2 — Clone & run directly (stdlib only, no install needed):**

```bash
git clone https://github.com/zeroghostjobs/ghost-job-detector.git
cd ghost-job-detector

# Check a direct ATS URL (with live API verification)
python3 ghost_detector.py --url "https://jobs.ashbyhq.com/linear/<job-id>"

# Check a LinkedIn/aggregator posting with known age & description
python3 ghost_detector.py \
  --url "https://www.linkedin.com/jobs/view/123456" \
  --age-days 60 \
  --text "Building a talent pool for future opportunities. Reposted 3 weeks ago."

# Output JSON for scripts or browser extensions
python3 ghost_detector.py --url "https://boards.greenhouse.io/stripe/jobs/12345" --json
```

### Example Output

```text
Ghost Risk Score: 95/100  [LIKELY_GHOST_JOB]
Detected Age:     75 days

Signals:
  [+20] Hosted on job aggregator (www.linkedin.com), not a direct company ATS
  [+30] Stale posting (75 days old — high ghost-job risk)
  [+25] Evergreen / talent-pipeline phrasing (often no immediate headcount)
  [+20] Listing explicitly marked as reposted
```

## Contributing New Rules

Found a new ghost-job pattern or aggregator domain? Edit [`rules.json`](rules.json) and open a Pull Request!

## Related Projects by ZeroGhostJobs

- 🏢 [awesome-direct-ats-companies](https://github.com/zeroghostjobs/awesome-direct-ats-companies) — Live-verified directory of tech & AI companies hiring directly on Ashby, Greenhouse, and Lever.
- 🌍 [daily-remote-tech-jobs](https://github.com/zeroghostjobs/daily-remote-tech-jobs) — Auto-updated daily feed of fresh direct-ATS remote tech & AI roles.
- 🔍 **[ZeroGhostJobs.com](https://zeroghostjobs.com)** — Search 120,000+ verified direct ATS boards in one place.

## License

MIT — see [LICENSE](LICENSE).
