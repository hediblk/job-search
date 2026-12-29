"""Offline checks for the public board reader and the private tracker."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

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

    def workspace(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        home = Path(directory.name)
        source = home / "tracker.json"
        source.write_bytes(json.dumps(self.data).encode())
        return home, tracker.revision(source.read_bytes())

    def test_preview_cli_reports_counts_without_writing_or_disclosing_records(self):
        home, revision = self.workspace()
        self.data["postings"][0]["title"] = "Private role name"
        self.data["applications"][0]["next_action"] = "Private action"
        self.data["last_sync_at"] = "2026-12-19T12:01:00Z"
        candidate = home / "candidate.json"
        candidate.write_bytes(json.dumps(self.data).encode())
        before = {p.name: p.read_bytes() for p in home.iterdir()}
        result = subprocess.run([sys.executable, str(SKILL / "scripts/tracker.py"), "preview",
                                 "--home", str(home), "--input", str(candidate), "--expected", revision],
                                check=True, capture_output=True, text=True)
        self.assertEqual(result.stdout.splitlines(), [
            "postings: 0 added, 1 changed, 0 removed",
            "applications: 0 added, 1 changed, 0 removed", "last_sync_at changed"])
        self.assertEqual({p.name: p.read_bytes() for p in home.iterdir()}, before)
        tracker.apply(home, self.data, revision)
        with self.assertRaisesRegex(ValueError, "Tracker changed"):
            tracker.preview(home, self.data, revision)

    def test_json_flags_are_distinct_from_counts_but_key_order_is_ignored(self):
        self.data["postings"][0]["flags"] = [{"remote": True, "other": False}]
        self.data["watchlist"] = [{"priority": 0}]
        home, revision = self.workspace()
        original = (home / "tracker.json").read_bytes()
        flags = self.data["postings"][0]["flags"]
        flags[0] = {"other": False, "remote": True}
        self.assertEqual(tracker.preview(home, self.data, revision), "No changes")
        tracker.apply(home, self.data, revision)
        self.assertFalse((home / "tracker.previous.json").exists())
        flags[0]["remote"] = 1
        self.data["watchlist"][0]["priority"] = False
        self.assertEqual(tracker.preview(home, self.data, revision).splitlines(),
                         ["postings: 0 added, 1 changed, 0 removed", "watchlist changed"])
        tracker.apply(home, self.data, revision)
        installed = json.loads((home / "tracker.json").read_bytes())
        self.assertIs(type(installed["postings"][0]["flags"][0]["remote"]), int)
        self.assertIs(installed["watchlist"][0]["priority"], False)
        self.assertEqual((home / "tracker.previous.json").read_bytes(), original)

    def test_preview_and_apply_protect_history(self):
        home, revision = self.workspace()
        source = home / "tracker.json"
        for update, expected in [
                ({"last_sync_at": None}, "last_sync_at"),
                ({"last_sync_at": "2026-12-19T12:30:00+01:00"}, "last_sync_at"),
                ({"submitted_at": None}, "changed submitted_at"),
                ({"status": "saved", "submitted_at": None, "submitted_cv_id": None}, "undo a submission")]:
            candidate = json.loads(source.read_bytes())
            if "last_sync_at" in update:
                candidate.update(update)
            else:
                candidate["applications"][2].update(update)
            for command in (tracker.preview, tracker.apply):
                with self.subTest(command=command.__name__, update=update):
                    with self.assertRaisesRegex(ValueError, expected):
                        command(home, candidate, revision)
                    self.assertEqual(tracker.revision(source.read_bytes()), revision)
                    self.assertEqual(list(home.iterdir()), [source])

    def test_noop_and_equivalent_sync_instant(self):
        home, revision = self.workspace()
        self.assertEqual(tracker.preview(home, self.data, revision), "No changes")
        self.data["last_sync_at"] = "2026-12-19T07:00:00-05:00"
        tracker.apply(home, self.data, revision)
        self.assertEqual(json.loads((home / "tracker.json").read_bytes()), self.data)

    def test_newer_or_ambiguous_schema_is_never_downgraded(self):
        home, _ = self.workspace()
        source = home / "tracker.json"
        for version in (True, 2):
            original = json.dumps({**self.data, "schema_version": version}).encode()
            source.write_bytes(original)
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "schema_version"):
                tracker.apply(home, self.data, tracker.revision(original))
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(list(home.iterdir()), [source])

    def test_reject_ambiguous_json_before_a_later_value_can_replace_history(self):
        for raw in ('{"applications":[],"applications":[1]}', '{"nested":{"id":1,"id":2}}',
                    '{"salary":NaN}', '{"number":Infinity}', '{"amount":1e999}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tracker.read_tracker(raw)

    def test_receipt_cannot_replace_more_recent_evidence_or_a_later_stage(self):
        home, revision = self.workspace()
        source = home / "tracker.json"
        app = self.data["applications"][1]
        app.update(status="applied", interview_at=None)
        for updated in (None, "2026-12-08", "2026-12-16", "2026-12-16T11:15:00-05:00",
                        "2026-12-16T16:45:00+01:00"):
            app["updated_at"] = updated
            for command in (tracker.preview, tracker.apply):
                with self.subTest(when=updated, command=command.__name__):
                    with self.assertRaisesRegex(ValueError, "updated_at|newer evidence"):
                        command(home, self.data, revision)
                    self.assertEqual(tracker.revision(source.read_bytes()), revision)
                    self.assertEqual(list(home.iterdir()), [source])
        app["updated_at"] = "2026-12-16T11:16:00-05:00"
        tracker.apply(home, self.data, revision)
        self.assertEqual(json.loads(source.read_bytes()), self.data)

    def test_non_serializable_candidate_never_rotates_backup(self):
        home, revision = self.workspace()
        backup = home / "tracker.previous.json"
        backup.write_bytes(b"previous version")
        before = {p.name: p.read_bytes() for p in home.iterdir()}
        for value in ("\ud800", float("inf")):
            self.data["metadata"] = value
            for command in (tracker.preview, tracker.apply):
                with self.subTest(value=value, command=command.__name__):
                    with self.assertRaises(ValueError):
                        command(home, self.data, revision)
                    self.assertEqual({p.name: p.read_bytes() for p in home.iterdir()}, before)

    def test_failed_install_keeps_both_generations_and_releases_lock(self):
        home, revision = self.workspace()
        backup = home / "tracker.previous.json"
        self.data["postings"][0]["title"] = "New title"
        replace = Path.replace

        def fail_install(temp, target):
            if target == home / "tracker.json":
                raise PermissionError("blocked by another process")
            return replace(temp, target)

        for previous in (None, b"previous version"):
            if previous:
                backup.write_bytes(previous)
            before = {p.name: p.read_bytes() for p in home.iterdir()}
            with self.subTest(previous=previous), patch.object(Path, "replace", fail_install):
                with self.assertRaisesRegex(PermissionError, "blocked"):
                    tracker.apply(home, self.data, revision)
                self.assertEqual({p.name: p.read_bytes() for p in home.iterdir()}, before)
        tracker.apply(home, self.data, revision)
        self.assertEqual(tracker.revision(backup.read_bytes()), revision)

    def test_failed_install_does_not_undo_another_backup_edit(self):
        home, revision = self.workspace()
        source = home / "tracker.json"
        backup = home / "tracker.previous.json"
        backup.write_bytes(b"previous version")
        self.data["postings"][0]["title"] = "New title"
        replace = Path.replace

        def competing_edit(temp, target):
            if target == source:
                backup.write_bytes(b"other editor")
                raise PermissionError("blocked")
            return replace(temp, target)

        with patch.object(Path, "replace", competing_edit), self.assertRaises(PermissionError):
            tracker.apply(home, self.data, revision)
        self.assertEqual(backup.read_bytes(), b"other editor")
        self.assertEqual(tracker.revision(source.read_bytes()), revision)
        self.assertEqual(set(home.iterdir()), {source, backup})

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


class Recovery(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.source = self.home / "tracker.json"
        self.backup = self.home / "tracker.previous.json"
        self.sample = (SKILL / "assets/example-dashboard.json").read_bytes()
        self.backup.write_bytes(self.sample)

    def files(self):
        return {p.name: p.read_bytes() for p in self.home.iterdir()}

    def recover_cli(self, *args):
        result = subprocess.run([sys.executable, str(SKILL / "scripts/tracker.py"), "recover",
                                 "--home", str(self.home), *args], check=True, capture_output=True, text=True)
        return result.stdout.strip()

    def test_missing_tracker_requires_explicit_recovery_instead_of_empty_init(self):
        with self.assertRaisesRegex(ValueError, "recover"):
            tracker.init(self.home)
        report = self.recover_cli()
        self.assertIn("missing", report)
        self.assertIn("6 postings and 4 applications", report)
        self.assertNotIn("MotionLab", report)
        self.assertEqual(self.files(), {self.backup.name: self.sample})
        token = report.split("--confirm ")[1]
        self.recover_cli("--confirm", token)
        self.assertEqual(self.files(), {self.source.name: self.sample, self.backup.name: self.sample})
        with self.assertRaisesRegex(ValueError, "valid"):
            tracker.recover(self.home, token)

    def test_preserves_damaged_bytes_and_valid_backup(self):
        broken = b'{"postings":[{"title":"private role"}], "truncated":'
        self.source.write_bytes(broken)
        before = self.files()
        report = tracker.recover(self.home)
        self.assertIn("damaged", report)
        self.assertNotIn("private role", report)
        self.assertEqual(self.files(), before)
        result = tracker.recover(self.home, report.split("--confirm ")[1])
        damaged, = self.home.glob("tracker.damaged-*.json")
        self.assertIn(damaged.name, result)
        self.assertEqual(self.files(), {self.source.name: self.sample, self.backup.name: self.sample,
                                        damaged.name: broken})

    def test_update_cannot_rotate_damaged_tracker_over_valid_backup(self):
        candidate = json.loads(self.sample)
        damaged = json.dumps({**candidate, "watchlist": None}).encode()
        self.source.write_bytes(damaged)
        before = self.files()
        for command in (tracker.preview, tracker.apply):
            with self.subTest(command=command.__name__), self.assertRaisesRegex(ValueError, "watchlist"):
                command(self.home, candidate, tracker.revision(damaged))
            self.assertEqual(self.files(), before)

    def test_failed_restore_leaves_no_unreported_damaged_copy(self):
        self.source.write_bytes(b"truncated")
        token = tracker.recover(self.home).split("--confirm ")[1]
        before = self.files()
        with patch.object(Path, "replace", side_effect=PermissionError("blocked")):
            with self.assertRaisesRegex(PermissionError, "blocked"):
                tracker.recover(self.home, token)
        self.assertEqual(self.files(), before)

    def test_backup_edit_during_staging_stops_update_and_restore(self):
        stage = tracker.staged_file
        edited = self.sample + b"\r\n"

        def competing_edit(home, contents):
            self.backup.write_bytes(edited)
            return stage(home, contents)

        candidate = json.loads(self.sample)
        candidate["postings"][0]["title"] = "New title"
        self.source.write_bytes(self.sample)
        with patch.object(tracker, "staged_file", competing_edit):
            with self.assertRaisesRegex(ValueError, "Backup changed"):
                tracker.apply(self.home, candidate, tracker.revision(self.sample))
        self.assertEqual(self.files(), {self.source.name: self.sample, self.backup.name: edited})

        self.source.write_bytes(b"truncated")
        self.backup.write_bytes(self.sample)
        token = tracker.recover(self.home).split("--confirm ")[1]
        with patch.object(tracker, "staged_file", competing_edit):
            with self.assertRaisesRegex(ValueError, "Recovery files changed"):
                tracker.recover(self.home, token)
        self.assertEqual(self.files(), {self.source.name: b"truncated", self.backup.name: edited})

    def test_restore_preserves_tracker_repaired_while_rechecking_backup(self):
        self.source.write_bytes(b"truncated")
        token = tracker.recover(self.home).split("--confirm ")[1]
        repaired = self.sample + b"\r\n"
        read = tracker.read_optional

        def repair_during_recheck(path):
            if path == self.backup and any(self.home.glob("tracker.damaged-*.json")):
                self.source.write_bytes(repaired)
            return read(path)

        with patch.object(tracker, "read_optional", repair_during_recheck):
            with self.assertRaisesRegex(ValueError, "Recovery files changed"):
                tracker.recover(self.home, token)
        self.assertEqual(self.files(), {self.source.name: repaired, self.backup.name: self.sample})

    def test_apply_and_restore_preserve_original_encoding_and_newlines(self):
        data = json.loads(self.sample)
        data["postings"][0]["title"] = "Recherche à Montréal • 東京 🚲"
        original = json.dumps(data, ensure_ascii=False, indent=2).replace("\n", "\r\n").encode("utf-8-sig")
        self.source.write_bytes(original)
        data["postings"][0]["next_action"] = "Résumé\r\nDeuxième ligne"
        revision = tracker.revision(original)
        self.assertIn("1 changed", tracker.preview(self.home, data, revision))
        tracker.apply(self.home, data, revision)
        self.assertEqual(json.loads(self.source.read_bytes()), data)
        self.assertEqual(self.backup.read_bytes(), original)
        broken = b"\xff\xfe\x00"
        self.source.write_bytes(broken)
        token = self.recover_cli().split("--confirm ")[1]
        self.recover_cli("--confirm", token)
        damaged, = self.home.glob("tracker.damaged-*.json")
        self.assertEqual(self.files(), {self.source.name: original, self.backup.name: original,
                                        damaged.name: broken})

    def test_refuses_wrong_version_healthy_tracker_or_invalid_backup(self):
        for current, backup in [(self.sample, self.sample), (b'{"schema_version":2}', self.sample),
                                (b"bad", b'{"schema_version":1,"schema_version":1}'),
                                (b"bad", b'{"schema_version":2}')]:
            self.source.write_bytes(current)
            self.backup.write_bytes(backup)
            before = self.files()
            with self.subTest(current=current[:20], backup=backup[:20]):
                for confirm in (None, "test"):
                    with self.assertRaises(ValueError):
                        tracker.recover(self.home, confirm)
                    self.assertEqual(self.files(), before)

    def test_confirmation_covers_both_files_and_respects_existing_lock(self):
        self.source.write_bytes(b"broken")
        token = tracker.recover(self.home).split("--confirm ")[1]
        for change, value in [(self.source, b"changed"), (self.backup, self.sample + b"\n"),
                              (self.home / ".apply.lock", b"busy")]:
            with self.subTest(change=change.name):
                self.source.write_bytes(b"broken")
                self.backup.write_bytes(self.sample)
                change.write_bytes(value)
                before = self.files()
                with self.assertRaisesRegex(ValueError, "changed|lock"):
                    tracker.recover(self.home, token)
                self.assertEqual(self.files(), before)
