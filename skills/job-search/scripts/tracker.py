"""Create, check, update and render a private job search tracker."""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import parse_qsl, urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"
STATUSES = {"saved", "dismissed", "applied", "interviewing", "offer", "rejected", "withdrawn", "no response"}
UNSUBMITTED = {"saved", "dismissed"}
APP_FIELDS = set("job_id status submitted_at updated_at evidence_url next_action follow_up_at "
                 "interview_at submitted_cv_id cover_letter_ref dismissal_reason".split())
DAY = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
INSTANT = DAY + r"T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{3}(?:[0-9]{3})?)?)?(?:Z|[+-][0-9]{2}:[0-5][0-9])"


def empty_tracker():
    return dict(schema_version=1, last_sync_at=None, watchlist=[], postings=[],
                cv_archetypes=[], applications=[])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_tracker(contents):
    def unique_fields(pairs):
        record = dict(pairs)
        require(len(record) == len(pairs), "Duplicate JSON field. Resolve the conflicting values first.")
        return record

    def invalid_number(value):
        raise ValueError(f"Invalid JSON number: {value}")

    return json.loads(contents, object_pairs_hook=unique_fields, parse_constant=invalid_number)


def check_date(value, label, instant=False):
    if value is None:
        return
    try:
        if isinstance(value, str):
            if not instant and re.fullmatch(DAY, value):
                return date.fromisoformat(value)
            if re.fullmatch(INSTANT, value):
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        pass
    expected = "a timestamp with offset such as 2027-01-05T14:00:00-05:00"
    if not instant:
        expected = "YYYY-MM-DD or " + expected
    raise ValueError(f"{label}: expected {expected}")


def unique_ids(rows, key="id"):
    ids = set()
    for row in rows:
        value = row[key]
        require(isinstance(value, str) and value.strip(), f"Missing {key}")
        require(value not in ids, f"Duplicate {key}: {value}")
        ids.add(value)
    return ids


def posting_url(value, key):
    require(isinstance(value, str) and not re.search(r"[\s\\]", value), f"{key}: invalid official_url")
    url = urlsplit(value)
    require(url.scheme == "https" and url.hostname and url.username is None,
            f"{key}: expected a public HTTPS posting URL")
    params = []
    for name, item in parse_qsl(url.query, keep_blank_values=True):
        lower = name.lower()
        require(lower not in {"token", "access_token", "session", "sessionid", "signature", "auth"},
                f"{key}: remove private parameters from official_url")
        if not lower.startswith("utm_") and lower not in {"gh_src", "gclid", "fbclid"}:
            params.append((name, item))
    # Preserve fragment routes and identifiers such as gh_jid.
    return url.hostname.lower(), url.port or 443, url.path.rstrip("/"), tuple(sorted(params)), url.fragment


def validate(data):
    require(data["schema_version"] == 1, "Expected schema_version 1")
    for name in ("watchlist", "postings", "cv_archetypes", "applications"):
        require(isinstance(data[name], list), f"Expected a list for {name}")
    check_date(data.get("last_sync_at"), "last_sync_at", instant=True)
    unique_ids(data["cv_archetypes"])
    variants = unique_ids(v for cv in data["cv_archetypes"] for v in cv["variants"])
    jobs = unique_ids(data["postings"])
    require(unique_ids(data["applications"], "job_id") <= jobs, "Application without posting")
    submitted = set()
    for app in data["applications"]:
        key = app["job_id"]
        unknown = set(app) - APP_FIELDS
        require(not unknown, f"{key}: unknown application fields {sorted(unknown)}")
        require(app["status"] in STATUSES, f"{key}: invalid application status")
        for field in ("submitted_at", "updated_at", "follow_up_at", "interview_at"):
            check_date(app.get(field), f"{key}.{field}", instant=field == "interview_at")
        for field in ("next_action", "cover_letter_ref", "dismissal_reason", "evidence_url"):
            require(app.get(field) is None or isinstance(app[field], str), f"{key}: invalid {field}")
        cv = app.get("submitted_cv_id")
        require(cv is None or cv in variants, f"{key}: unknown submitted CV")
        if app["status"] not in UNSUBMITTED:
            submitted.add(key)
        else:
            require(not cv and not app.get("interview_at") and not app.get("submitted_at"),
                    f"{key}: no submission for this status")

    urls, posting_keys, requisitions = set(), set(), set()
    for job in data["postings"]:
        key = job["id"]
        for field in ("title", "employer"):
            require(isinstance(job[field], str) and job[field].strip(), f"{key}: missing {field}")
        for field in ("location", "salary", "next_action"):
            require(job.get(field) is None or isinstance(job[field], str), f"{key}: invalid {field}")
        identity = job.get("posting_key")
        if identity is not None:
            require(isinstance(identity, str) and identity.strip() and identity not in posting_keys,
                    f"{key}: invalid or duplicate posting_key")
            posting_keys.add(identity)
        if job.get("requisition_id"):
            req = (job["employer"].casefold(), str(job["requisition_id"]).casefold())
            if req in requisitions:
                print(f"{key}: shared requisition. Match by posting key or URL.", file=sys.stderr)
            requisitions.add(req)
        if job.get("official_url") is not None:
            url = posting_url(job["official_url"], key)
            require(url not in urls, f"{key}: duplicate official_url")
            urls.add(url)
        else:
            require(key in submitted and job["status"] != "open", f"{key}: missing official_url")
        require(job.get("work_mode") in {None, "remote", "hybrid", "on-site"},
                f"{key}: invalid work mode")
        require(job["status"] in {"open", "closed"} or
                (job["status"] == "unknown" and key in submitted), f"{key}: invalid posting status")
        if job["status"] == "closed":
            require(job.get("closure_evidence"), f"{key}: missing closure evidence")
        require(job.get("cv_id") is None or job["cv_id"] in variants, f"{key}: unknown CV")
        fit = job.get("fit")
        if fit is not None or key not in submitted:
            require(isinstance(fit, dict) and fit.get("tier") in {"top fit", "good fit", "needs clarification"}
                    and isinstance(fit.get("reason"), str) and fit["reason"].strip(),
                    f"{key}: invalid fit or missing reason")
        deadline = job["deadline"]
        state, when = deadline["status"], deadline["at"]
        require(state in {"published", "rolling", "unstated"} and
                (state == "published") == (when is not None), f"{key}: invalid deadline")
        check_date(when, f"{key}.deadline.at")
        check_date(job.get("posted_at"), f"{key}.posted_at")
        check_date(job.get("verified_at"), f"{key}.verified_at", instant=True)


def init(home):
    home.mkdir(mode=0o700, exist_ok=True, parents=True)
    if os.name == "posix" and home.stat().st_mode & 0o077:
        print("Check folder permissions. Other users may have access.", file=sys.stderr)
    for folder in ("cv", "drafts"):
        (home / folder).mkdir(exist_ok=True, mode=0o700)
    for name, contents in [("profile.md", "# Search profile\n"),
                           ("tracker.json", json.dumps(empty_tracker(), indent=2) + "\n")]:
        try:
            with (home / name).open("x", encoding="utf-8") as stream:
                stream.write(contents)
        except FileExistsError:
            pass


def atomic_write(path, contents):
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(tmp.name)
    try:
        with tmp:
            tmp.write(contents)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def revision(contents):
    return hashlib.sha256(contents).hexdigest()


def documents(data):
    return {v["id"]: v.get("document_url") for cv in data["cv_archetypes"] for v in cv["variants"]}


def check_update(source, candidate, expected):
    validate(candidate)
    original = source.read_bytes()
    require(revision(original) == expected, "Tracker changed. Reread and merge before retrying.")
    prior = read_tracker(original)
    for name, key in (("postings", "id"), ("applications", "job_id")):
        require(unique_ids(prior[name], key) <= unique_ids(candidate[name], key),
                f"Refusing to drop existing {name}")
    previous_sync = check_date(prior.get("last_sync_at"), "previous last_sync_at", instant=True)
    if previous_sync:
        next_sync = check_date(candidate.get("last_sync_at"), "last_sync_at", instant=True)
        require(next_sync and next_sync >= previous_sync, "Cannot clear or rewind last_sync_at")

    keys = {job["id"]: job.get("posting_key") for job in prior["postings"]}
    for job in candidate["postings"]:
        old_key = keys.get(job["id"])
        require(not old_key or old_key == job.get("posting_key"),
                f"{job['id']}: cannot replace the original posting key")

    previous_apps = {a["job_id"]: a for a in prior["applications"]}
    original_docs, new_docs = documents(prior), documents(candidate)
    for app in candidate["applications"]:
        previous = previous_apps.get(app["job_id"], {})
        sent = previous.get("submitted_cv_id")
        if sent and original_docs.get(sent):
            require(new_docs.get(sent) == original_docs[sent], f"{sent}: submitted CV path changed")
        if previous.get("status") in STATUSES - UNSUBMITTED:
            require(app["status"] not in UNSUBMITTED,
                    f"{app['job_id']}: cannot undo a submission")
        for field in ("submitted_at", "submitted_cv_id", "cover_letter_ref"):
            if previous.get(field):
                require(previous[field] == app.get(field), f"{app['job_id']}: changed {field}")
    return original, prior


def preview(home, candidate, expected):
    _, prior = check_update(home / "tracker.json", candidate, expected)
    if prior == candidate:
        return "No changes"
    lines = []
    for name, key in (("postings", "id"), ("applications", "job_id"), ("cv_archetypes", "id")):
        before = {row[key]: row for row in prior[name]}
        after = {row[key]: row for row in candidate[name]}
        changed = sum(before[k] != after[k] for k in before.keys() & after.keys())
        added = len(after.keys() - before.keys())
        removed = len(before.keys() - after.keys())
        if added or changed or removed:
            lines.append(f"{name}: {added} added, {changed} changed, {removed} removed")
    for field in ("watchlist", "last_sync_at"):
        if prior.get(field) != candidate.get(field):
            lines.append(f"{field} changed")
    return "\n".join(lines) or "Record order or other metadata changed"


def apply(home, candidate, expected):
    """Install a complete candidate only against the revision it was based on."""
    source = home / "tracker.json"
    lock = home / ".apply.lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError("Another update holds .apply.lock. Retry after it finishes.") from None
    try:
        original, prior = check_update(source, candidate, expected)
        if candidate != prior:
            atomic_write(home / "tracker.previous.json", original)
            require(source.read_bytes() == original, "Tracker changed. Reread and merge.")
            atomic_write(source, (json.dumps(candidate, indent=2, ensure_ascii=False) + "\n").encode())
    finally:
        lock.unlink()


def render(data, home, demo=False):
    # Omit message references, document paths and any unused fields.
    snapshot = {"schema_version": 1, "last_sync_at": data.get("last_sync_at"),
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if demo:
        snapshot["demo_at"] = snapshot["generated_at"] = "2026-12-21T12:00:00Z"
    for name, fields in {
        "postings": "id employer title location work_mode salary status cv_id official_url next_action verified_at",
        "applications": "job_id status next_action follow_up_at interview_at submitted_cv_id",
    }.items():
        snapshot[name] = [{k: row.get(k) for k in fields.split()} for row in data[name]]
    for row, job in zip(snapshot["postings"], data["postings"]):
        row["deadline"] = {k: job["deadline"][k] for k in ("status", "at")}
        row["fit"] = {k: job["fit"][k] for k in ("tier", "reason")} if job.get("fit") else None
    template = (ASSETS / "dashboard.html").read_text(encoding="utf-8")
    marker = '<script type="application/json" id="snapshot">null</script>'
    require(template.count(marker) == 1, "Missing dashboard placeholder")
    payload = json.dumps(snapshot).replace("<", "\\u003c")
    page = template.replace(marker, marker.replace("null", payload))
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    atomic_write(home / "dashboard.html", page.encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "check", "render", "preview", "apply"])
    parser.add_argument("--home", type=Path, default=Path.home() / ".job-search")
    parser.add_argument("--input", type=Path, help="Alternate tracker or complete candidate for preview or apply")
    parser.add_argument("--expected", help="Revision printed by check before editing")
    args = parser.parse_args()
    home = args.home.expanduser()
    os.umask(0o077)
    if args.command == "init":
        init(home)
        print(f"Workspace ready in {home}")
        return
    if args.command in {"preview", "apply"} and not (args.input and args.expected):
        parser.error(f"{args.command} needs --input and --expected")
    source = args.input.expanduser() if args.input else home / "tracker.json"
    contents = source.read_bytes()
    data = read_tracker(contents)
    if args.command == "preview":
        print(preview(home, data, args.expected))
        return
    if args.command == "apply":
        apply(home, data, args.expected)
        print("Tracker up to date")
        return
    validate(data)
    print(f"Checked {len(data['postings'])} postings and {len(data['applications'])} applications")
    if args.command == "render":
        render(data, home, demo=source.resolve() == (ASSETS / "example-dashboard.json").resolve())
        print(home / "dashboard.html")
    else:
        print(f"Revision {revision(contents)}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        raise SystemExit(f"Tracker error: {error}")
