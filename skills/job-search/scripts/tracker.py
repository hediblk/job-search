"""Create, check and render a private job search tracker using only Python."""
import argparse
import json
import os
from datetime import date, datetime
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"
STATUSES = {"saved", "applied", "interviewing", "offer", "rejected", "withdrawn", "no response"}


def empty_tracker():
    return dict(schema_version=1, last_sync_at=None, watchlist=[], postings=[],
                cv_archetypes=[], applications=[])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_date(value, instant=False):
    if value is None:
        return
    require(isinstance(value, str), "Expected an ISO date or timestamp")
    if len(value) == 10 and not instant:
        date.fromisoformat(value)
    else:
        require("T" in value, f"Expected a timestamp: {value}")
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(parsed.tzinfo is not None, f"Missing timezone in {value}")


def unique_ids(rows, key="id"):
    ids = set()
    for row in rows:
        value = row[key]
        require(isinstance(value, str) and value.strip(), f"Missing {key}")
        require(value not in ids, f"Duplicate {key}: {value}")
        ids.add(value)
    return ids


def validate(data):
    require(data["schema_version"] == 1, "Expected schema_version 1")
    for name in ("watchlist", "postings", "cv_archetypes", "applications"):
        require(isinstance(data[name], list), f"Expected a list for {name}")
    check_date(data.get("last_sync_at"), instant=True)
    unique_ids(data["cv_archetypes"])
    variants = unique_ids(v for cv in data["cv_archetypes"] for v in cv["variants"])
    jobs = unique_ids(data["postings"])
    for job in data["postings"]:
        key = job["id"]
        for field in ("title", "employer", "official_url"):
            require(isinstance(job[field], str) and job[field].strip(), f"{key}: missing {field}")
        url = urlsplit(job["official_url"])
        require(url.scheme == "https" and url.hostname and url.username is None,
                f"{key}: expected an HTTPS posting URL without credentials")
        require(job.get("work_mode") in {None, "remote", "hybrid", "on-site"},
                f"{key}: invalid work mode")
        require(job["status"] in {"open", "closed"}, f"{key}: invalid posting status")
        if job["status"] == "closed":
            require(job.get("closure_evidence"), f"{key}: missing closure evidence")
        require(job.get("cv_id") is None or job["cv_id"] in variants, f"{key}: unknown CV")
        fit = job["fit"]
        require(fit["tier"] in {"top fit", "good fit", "needs clarification"} and
                isinstance(fit["reason"], str) and fit["reason"].strip(),
                f"{key}: invalid fit or missing reason")
        deadline = job["deadline"]
        state, when = deadline["status"], deadline["at"]
        require(state in {"published", "rolling", "unstated"} and
                (state == "published") == (when is not None), f"{key}: invalid deadline")
        check_date(when)
        check_date(job.get("posted_at"))
        check_date(job.get("verified_at"), instant=True)
    require(unique_ids(data["applications"], "job_id") <= jobs, "Application without posting")
    for app in data["applications"]:
        require(app["status"] in STATUSES, f"{app['job_id']}: invalid application status")
        for field in ("submitted_at", "updated_at", "follow_up_at"):
            check_date(app.get(field))


def init(home):
    home.mkdir(mode=0o700, exist_ok=True, parents=True)
    for folder in ("cv", "drafts"):
        (home / folder).mkdir(exist_ok=True, mode=0o700)
    for name, contents in [("profile.md", "# Search profile\n"),
                           ("tracker.json", json.dumps(empty_tracker(), indent=2) + "\n")]:
        try:
            with (home / name).open("x", encoding="utf-8") as stream:
                stream.write(contents)
        except FileExistsError:
            pass


def render(data, home):
    # Leave inbox references, document paths and other unused fields out of the HTML.
    snapshot = {"schema_version": 1}
    for name, fields in {
        "postings": "id employer title location work_mode salary status cv_id official_url next_action",
        "applications": "job_id status next_action follow_up_at",
    }.items():
        snapshot[name] = [{k: row.get(k) for k in fields.split()} for row in data[name]]
    for row, job in zip(snapshot["postings"], data["postings"]):
        row["deadline"] = {k: job["deadline"][k] for k in ("status", "at")}
        row["fit"] = {k: job["fit"][k] for k in ("tier", "reason")}
    template = (ASSETS / "dashboard.html").read_text(encoding="utf-8")
    marker = '<script type="application/json" id="snapshot">null</script>'
    require(template.count(marker) == 1, "Missing dashboard placeholder")
    payload = json.dumps(snapshot).replace("<", "\\u003c")
    page = template.replace(marker, marker.replace("null", payload))
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=home, delete=False, mode="w", encoding="utf-8") as tmp:
        tmp.write(page)
    Path(tmp.name).replace(home / "dashboard.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "check", "render"])
    parser.add_argument("--home", type=Path, default=Path.home() / ".job-search")
    parser.add_argument("--input", type=Path, help="Alternative tracker to check or render")
    args = parser.parse_args()
    home = args.home.expanduser()
    os.umask(0o077)
    if args.command == "init":
        init(home)
        print(f"Workspace ready in {home}")
        return
    source = args.input.expanduser() if args.input else home / "tracker.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    validate(data)
    print(f"Checked {len(data['postings'])} postings and {len(data['applications'])} applications")
    if args.command == "render":
        render(data, home)
        print(home / "dashboard.html")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        raise SystemExit(f"Tracker error: {error}")
