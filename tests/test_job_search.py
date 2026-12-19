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
