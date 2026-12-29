# Private records

Use one writable source per search. Default to `~/.job-search/profile.md` and `~/.job-search/tracker.json` outside any repository. Keep originals and variants in `cv/` and drafts in `drafts/` there. Use the same folder for scheduled runs. If the applicant opts out of storage, return changes in chat only.

## Local workflow

Run commands from the skill folder with Python 3.9+ and no packages. On Windows use `py -3` if needed. Append `--home "/path/to/private/folder"` to every command for a custom location.

1. Run `python3 scripts/tracker.py init` once. It creates missing files without resetting records. Complete the profile as described in [setup](init.md).
2. Before editing, run `python3 scripts/tracker.py check` and retain the printed revision. Read the current JSON. Merge by key, preserving manual edits and history. Write the complete candidate to a new private temporary file in the same folder.
3. Run `python3 scripts/tracker.py preview --input "/path/to/candidate.json" --expected REVISION` to check the merge and see counts of added, changed and removed records. This reads both files without locking or writing. Check any unexpected changes in the private candidate.
4. Run `python3 scripts/tracker.py apply --input "/path/to/candidate.json" --expected REVISION` with the original revision. This repeats the checks under a lock, keeps one previous copy in `tracker.previous.json` and replaces the tracker atomically. If the revision changed, reread and merge again. Never substitute a fresh revision without redoing the merge. Remove the temporary candidate after success. If validation fails, report and resolve the specific problem. Never reset a tracker or discard conflicting records.
5. Run `python3 scripts/tracker.py render` after a successful scan, sync or edit unless disabled. Report if the snapshot is stale. Keep `dashboard.html` and the backup private. For recovery, compare the backup with the current tracker and confirm any reversal with the applicant first.

Preview and apply validate both the current tracker and the candidate so a damaged tracker cannot replace a usable backup. The revision in `--expected` identifies the current tracker. If the candidate changes, preview it again. Keep other editors closed during updates because the lock only coordinates helper commands.

Both commands protect confirmed submission dates, sent CVs, letters and posting keys. They reject a change from a submitted application back to saved or dismissed, and refuse to clear or rewind an existing inbox cursor. Preserve that cursor during manual edits. For duplicate JSON fields, resolve the competing values in the private file before retrying.

Keep the latest evidence time in `updated_at` for submitted applications. Returning a later stage to applied requires newer evidence. When either value is a calendar date, the helper compares the recorded dates. When both are timestamps, it compares the instants including their offsets. If an older receipt fills in a missing submission detail, keep the current status, evidence time and interview schedule.

Without Python, create the same files manually. Read and compare before each write, keep a private backup and avoid concurrent edits. Open [dashboard.html](../assets/dashboard.html) and choose the JSON file each time. Without file access, return the shortlist and upcoming actions in chat.

```json
{"schema_version":1,"last_sync_at":null,"watchlist":[],"postings":[],"cv_archetypes":[],"applications":[]}
```

## Recover from a backup

If `tracker.json` still passes `check`, compare the two files privately and merge selected changes through the usual preview and apply steps. Only recover a missing or damaged tracker. If the tracker is missing but a backup exists, `init` stops to protect the backup.

1. Run `python3 scripts/tracker.py recover`. This validates `tracker.previous.json` and reports record counts and a confirmation token without writing. Use the same `--home` throughout.
2. Review the backup and any readable parts of the damaged tracker privately. Explain which recent edits, submissions or inbox progress may be missing. Get the applicant's confirmation before restoring.
3. Run `python3 scripts/tracker.py recover --confirm TOKEN` with the token from that review. The helper checks both files again under the update lock. If either changed, start the review again. It saves damaged bytes in a private `tracker.damaged-*.json` file and keeps the backup intact.
4. Run `check`. Reconcile any later changes from the damaged copy or confirmed evidence, then run `render` to refresh the dashboard. Keep an older sync cursor until a complete authorized sync succeeds.

## Match records

- For each new board listing use `posting_key` from the helper as `id`, such as `greenhouse:stripe:8138044`. For other verified postings use the canonical URL. Store public HTTPS links only. Strip tracking and session parameters. Keep job identifiers such as `gh_jid`.
- Look up both the scoped posting key and canonical URL before adding a record. Preserve existing IDs and application links when adding a posting key to an older record. If the matches conflict, pause that update and report it. Never merge by title or requisition alone. Multiple posts can share one requisition, and placeholders such as "See Opening ID" mean unknown.
- For an applicant-confirmed past submission without a listing, assign a unique local ID such as `import:001`. Use posting status `unknown`, an unstated deadline and null URL, fit and verification time when unavailable. Include the application in the same update. Link a verified listing later only after an unambiguous match.

## Version 1 fields

See the [fictional tracker](../assets/example-dashboard.json). Use null for unknown values. Use `YYYY-MM-DD` for calendar dates and `2027-01-06T14:00:00-05:00` or `2027-01-06T19:00:00Z` for instants. Keep date-only deadlines as dates. Keep `last_sync_at` null until an authorized inbox sync succeeds. Watchlist entries are public careers URLs.

| Collection | Fields and rules |
| --- | --- |
| postings | `id`, `posting_key`, `employer`, `title`, `location` (all relevant locations in one string), `work_mode` (remote, hybrid, on-site), `seniority`, `salary` (quoted range, currency and period), `source`, `official_url`, `requisition_id`, `posted_at`, `verified_at`, `start`, `status` (open, closed or unknown for imports), `closure_evidence`, `deadline`, `fit`, `cv_id`, `next_action` |
| deadline | `status` is published with `at`, or rolling or unstated with `at` null. Use rolling only if explicit. If a time lacks a timezone, preserve the quoted time in the action and flag it. |
| fit | `tier` is top fit, good fit or needs clarification. Give a specific `reason`. For a past application without evidence to rate fit, leave the whole fit null. |
| cv_archetypes | `id`, `label`, `target_roles` and `emphasize` lists, `variants` list. Each variant has a unique `id`, `language` and `document_url` (private URL or relative file path). A posting's `cv_id` is a recommendation. |
| applications | One per `job_id`. Use `status` (saved, dismissed, applied, interviewing, offer, rejected, withdrawn or no response), `submitted_at`, `submitted_cv_id`, `cover_letter_ref`, `updated_at`, `evidence_url` (private message link or reference), `next_action`, `interview_at`, `follow_up_at` and optional `dismissal_reason`. |

Only record the confirmed variant actually sent in `submitted_cv_id`. Keep its file and private letter reference unchanged. On older records, ask which version was sent when needed. Never guess from the recommendation. Set `dismissed` only on request for a job the applicant has not applied to. Preserve it until explicitly restored to saved. No response requires applicant confirmation.

Show open jobs with no application or only a saved one as opportunities. Upcoming counts each deadline, interview and follow-up separately in date order. Keep saved reminders and overdue actions. A closed posting can still have an interview. Omit dismissed, rejected, withdrawn and no response records from Upcoming. Keep their history.

## Optional private Sheet

Use the selected private Sheet as the source. Create Postings and Applications tabs with one column per field, using dotted headers such as `deadline.at` for nested objects. Use CV Index with one row per variant, repeated archetype fields, `variant_id`, `language` and `document_url`. Store list cells as JSON. Use Watchlist with one URL per row and Settings with `schema_version` and `last_sync_at`. Write untrusted values as literal text, never formulas. Rebuild Upcoming from the rules above after each change.

If write access fails, report the unapplied changes and leave the sync cursor unchanged. Never create a competing tracker. If a local dashboard is requested, reconstruct the same JSON in an approved private export and use `render --input "/path/to/export.json"`. Never publish the snapshot.
