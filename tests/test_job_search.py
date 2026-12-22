"""Offline checks for the public board reader and the private tracker."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "job-search"
sys.path.insert(0, str(SKILL / "scripts"))
import boards
import tracker


class PublicBoards(unittest.TestCase):
    def test_only_matching_listed_jobs_are_returned(self):
        url = "https://example.com/jobs/10"
        cases = {
            "greenhouse": {"jobs": [dict(id=10, title="Data Analyst", absolute_url=url)]},
            "lever": [dict(id=10, text="Data Analyst", hostedUrl=url),
                      dict(id=20, text="Writer", hostedUrl=url)],
            "ashby": {"jobs": [dict(id=10, title="Data Analyst", jobUrl=url),
                               dict(id=20, title="Data Analyst", jobUrl=url, isListed=False)]},
        }
        for provider, payload in cases.items():
            with self.subTest(provider=provider):
                result = list(boards.leads(provider, payload, ["analyst"]))
                self.assertEqual([(r["posting_id"], r["official_url"]) for r in result], [("10", url)])


class PrivateTracker(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads((SKILL / "assets/example-dashboard.json").read_text(encoding="utf-8"))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def test_setup_preserves_existing_records(self):
        tracker.init(self.home)
        source = self.home / "tracker.json"
        tracker.validate(json.loads(source.read_text()))
        source.write_text(json.dumps(self.sample))
        (self.home / "profile.md").write_text("My profile")
        tracker.init(self.home)
        self.assertEqual(json.loads(source.read_text()), self.sample)
        self.assertEqual((self.home / "profile.md").read_text(), "My profile")

    def test_invalid_records_are_rejected(self):
        tracker.validate(self.sample)
        for key, value in [("job_id", "missing"), ("status", "wrong")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                tracker.validate({**self.sample, "applications": [{**self.sample["applications"][0], key: value}]})
        self.sample["postings"][0]["deadline"]["at"] = None
        with self.assertRaises(ValueError):
            tracker.validate(self.sample)

    def test_dashboard_embeds_data_as_text_and_omits_private_links(self):
        title = "</script><script>alert(1)</script>"
        self.sample["postings"][0]["title"] = title
        self.sample["applications"][0]["evidence_url"] = "private-inbox-link"
        tracker.render(self.sample, self.home)
        page = (self.home / "dashboard.html").read_text(encoding="utf-8")
        self.assertNotIn(title, page)
        self.assertNotIn("private-inbox-link", page)
        self.assertNotIn("cv/data-science-en.docx", page)
        data = json.loads(page.split('id="snapshot">')[1].split("</script>")[0])
        self.assertEqual(data["postings"][0]["title"], title)
        self.assertEqual(len(data["applications"]), len(self.sample["applications"]))


class Discovery(unittest.TestCase):
    def test_placeholder_requisitions_and_intern_titles(self):
        jobs = [dict(id=i, title=title, absolute_url=f"https://example.com/?gh_jid={i}",
                     requisition_id="See Opening ID") for i, title in enumerate(
                         ["Data Intern", "Engineering Internship", "Internal Audit", "International Sales"])]
        rows = list(boards.leads("greenhouse", {"jobs": jobs}, ["intern"], "example"))
        self.assertEqual([r["posting_key"] for r in rows], ["greenhouse:example:0", "greenhouse:example:1"])
        self.assertTrue(all(r["requisition_id"] is None for r in rows))

    def test_secondary_locations_and_workplace(self):
        job = dict(id="12", title="Developer", jobUrl="https://example.com/jobs/12",
                   location="US", secondaryLocations=[{"location": "Canada"}],
                   workplaceType="Remote", isRemote=True, publishedAt="2026-12-12T14:00:00Z")
        row, = boards.leads("ashby", {"jobs": [job]}, None, "example")
        self.assertEqual(row["locations"], ["US", "Canada"])
        self.assertTrue(row["is_remote"])
        self.assertEqual(row["posted_at"], job["publishedAt"])


class ApplicationHistory(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "assets/example-dashboard.json").read_text(encoding="utf-8"))

    def test_import_and_dismissal(self):
        self.data["postings"][3].update(status="unknown", official_url=None, fit=None)
        self.data["applications"][0]["status"] = "dismissed"
        tracker.validate(self.data)

    def test_invalid_dates_typos_and_duplicate_listings(self):
        app = self.data["applications"][1]
        for field, value in [("followup_at", "2027-01-12"), ("interview_at", "2027-01-12T10Z"),
                             ("submitted_cv_id", "nonexistent")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                tracker.validate({**self.data, "applications": [{**app, field: value}]})
        jobs = self.data["postings"]
        jobs[1]["official_url"] = jobs[0]["official_url"] + "?utm_source=board"
        with self.assertRaisesRegex(ValueError, "duplicate official_url"):
            tracker.validate(self.data)

    def test_commit_preserves_previous_version_and_rejects_stale_or_changed_submissions(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            source = home / "tracker.json"
            original = json.dumps(self.data).encode()
            source.write_bytes(original)
            self.data["postings"][3]["cv_id"] = "data-science-en"
            tracker.apply(home, self.data, tracker.revision(original))
            self.assertEqual((home / "tracker.previous.json").read_bytes(), original)
            current = source.read_bytes()
            self.assertEqual(json.loads(current)["applications"][1]["submitted_cv_id"], "backend-en")
            with self.assertRaisesRegex(ValueError, "Tracker changed"):
                tracker.apply(home, self.data, tracker.revision(original))
            self.data["applications"][1]["submitted_cv_id"] = "data-science-en"
            with self.assertRaisesRegex(ValueError, "changed submitted_cv_id"):
                tracker.apply(home, self.data, tracker.revision(current))
            self.assertEqual(source.read_bytes(), current)
