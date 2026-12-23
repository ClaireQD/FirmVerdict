---
name: nvd-query
description: How to query NVD API 2.0 and the local caching mechanism. The standard entry point for advisory-analyst to fetch CVE metadata.
---

# NVD Query Manual

## Standard entry point
```bash
python tools/nvd_client.py fetch CVE-2020-9054          # fetch and cache (sqlite)
python tools/nvd_client.py show CVE-2020-9054           # print summary (description/CPE/references)
python tools/nvd_client.py refs  CVE-2020-9054          # list references only (find exploit/patch)
```

## Cache
- Location: `tools/nvd_cache.sqlite` (git-ignored); cache hits within 24 hours
- API rate limit: without a key, 5 requests/30 seconds — the batch script already has built-in sleeps; do not call in parallel

## Fallback paths
- NVD timeout/blocked: use WebFetch on the page version at `https://nvd.nist.gov/vuln/detail/<CVE>`; or `curl https://cveawg.mitre.org/api/cve/<CVE>` (MITRE source)
- Patch diffs are usually obtained from GitHub commits / vendor advisories among the references: the links listed by `refs` are sorted by priority

## Output destination
advisory-analyst saves results as `cases/<id>/advisory/nvd.json` + `refs.md` (with a per-link usage note: PoC / patch / advisory / vendor).
