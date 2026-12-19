"""List public ATS leads. No credentials, application requests or tracker writes."""
import argparse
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


def leads(provider, payload, terms):
    jobs = payload if provider.startswith("lever") else payload["jobs"]
    if not isinstance(jobs, list):
        raise ValueError("Expected a list of jobs")
    for job in jobs:
        if job.get("isListed") is False:
            continue
        if provider == "greenhouse":
            title, url = html.unescape(job["title"]), job["absolute_url"]
            location = (job.get("location") or {}).get("name")
        elif provider == "ashby":
            title, url = job["title"], job["jobUrl"]
            location = job.get("location")
        else:
            title, url = job["text"], job["hostedUrl"]
            location = (job.get("categories") or {}).get("location")
        if terms and not any(term.casefold() in title.casefold() for term in terms):
            continue
        yield {"title": title, "location": location, "official_url": url,
               "posting_id": str(job["id"]), "requisition_id": job.get("requisition_id")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=ENDPOINTS)
    parser.add_argument("board", help="Public board slug from the employer's careers page")
    parser.add_argument("--match", action="append", help="Title contains this text (repeat for OR)")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9._-]*", args.board):
        parser.error("Pass the board slug alone, without a URL or query")
    url = ENDPOINTS[args.provider].format(args.board)
    try:
        request = Request(url, headers={
            "User-Agent": "JobSearch/1.0 (+https://github.com/hediblk/job-search)",
            "Accept": "application/json",
        })
        with urlopen(request, timeout=20) as page:
            jobs = list(leads(args.provider, json.load(page), args.match))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"Could not read {url}. Report a coverage gap. {error}")
    print(json.dumps({"source": url, "leads": jobs}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
