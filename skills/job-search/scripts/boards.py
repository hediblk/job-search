"""List public ATS leads. No credentials, application requests or tracker writes."""
import argparse
from datetime import datetime, timezone
import html
import json
import re
import sys
from urllib.request import Request, urlopen

ENDPOINTS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
    "lever-eu": "https://api.eu.lever.co/v0/postings/{}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}",
}


def matches(title, term):
    if term.casefold() == "intern":
        return re.search(r"\bintern(?:ship)?s?\b", title, re.I)
    return term.casefold() in title.casefold()


def leads(provider, payload, terms, board=None):
    jobs = payload if provider.startswith("lever") else payload["jobs"]
    if not isinstance(jobs, list):
        raise ValueError("Expected a list of jobs")
    for job in jobs:
        if job.get("isListed") is False:
            continue
        extra = []
        posted_at = created_at = None
        if provider == "greenhouse":
            title, url = html.unescape(job["title"]), job["absolute_url"]
            location = (job.get("location") or {}).get("name")
            posted_at = job.get("first_published")
        elif provider == "ashby":
            title, url = job["title"], job["jobUrl"]
            location = job.get("location")
            extra = [entry.get("location") for entry in job.get("secondaryLocations") or []]
            posted_at = job.get("publishedAt")
        else:
            title, url = job["text"], job["hostedUrl"]
            categories = job.get("categories") or {}
            location = categories.get("location")
            extra = categories.get("allLocations") or []
            if isinstance(job.get("createdAt"), (int, float)):
                created_at = datetime.fromtimestamp(job["createdAt"] / 1000, timezone.utc).isoformat(timespec="milliseconds")
        if terms and not any(matches(title, term) for term in terms):
            continue
        locations = list(dict.fromkeys(item for item in [location, *extra] if item))
        req = str(job.get("requisition_id") or "").strip()
        if req.casefold() in {"see opening id", "n/a", "none", "tbd", "-"}:
            req = ""
        yield {
            "title": title, "official_url": url, "posting_id": str(job["id"]),
            "posting_key": f"{provider}:{board}:{job['id']}" if board else None,
            "requisition_id": req or None, "location": " · ".join(locations) or None,
            "locations": locations, "country": job.get("country"),
            "is_remote": job.get("isRemote"), "workplace_type": job.get("workplaceType"),
            "posted_at": posted_at, "created_at": created_at,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=ENDPOINTS)
    parser.add_argument("board", help="Public board slug from the employer's careers page")
    parser.add_argument("--match", action="append", help="Title contains text (repeat for OR). "
                        "Use intern for whole words intern, internship and their plurals.")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9._-]*", args.board):
        parser.error("Pass the board slug alone, without a URL or query")
    url = ENDPOINTS[args.provider].format(args.board)
    try:
        request = Request(url, headers={
            "User-Agent": "JobSearch/1.1 (+https://github.com/hediblk/job-search)",
            "Accept": "application/json",
        })
        with urlopen(request, timeout=20) as page:
            jobs = list(leads(args.provider, json.load(page), args.match, args.board))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"Could not read {url}. Report a coverage gap. {error}")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"source": url, "leads": jobs}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
