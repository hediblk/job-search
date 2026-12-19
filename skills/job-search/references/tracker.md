# Private records

Use one writable source per search. Default to `~/.job-search/profile.md` and `~/.job-search/tracker.json` outside any repository. Keep originals and variants in `cv/` and drafts in `drafts/` there. Use the same folder on every run, including scheduled runs. If the applicant opts out of storage, return changes in chat only.

## Local workflow

Run these commands from the skill folder with Python 3.9+ and no packages. Append `--home "/path/to/private/folder"` to any command for a custom location.

- `python3 scripts/tracker.py init` creates missing files and folders without resetting existing records. Complete the profile as described in [setup](init.md).
- Read current JSON before editing. Merge by key, preserving manual edits and history. Stage changes in a private temporary file in the same folder. Run `python3 scripts/tracker.py check --input "/path/to/candidate.json"`. After success, confirm the original has not changed and replace it atomically. If it changed, reread and merge again. Never reset an invalid tracker.
- `python3 scripts/tracker.py render` checks the saved file and refreshes `dashboard.html`. Run after a successful scan, sync or edit unless disabled. Report if the snapshot is stale. The dashboard is read-only and contains private records. Keep it local.

Without Python, create the same files manually. Start with the empty object below. Open [dashboard.html](../assets/dashboard.html) and choose the JSON file each time. The page reads it in the browser. Without file access, return the shortlist and upcoming actions in chat.

```json
{"schema_version":1,"last_sync_at":null,"watchlist":[],"postings":[],"cv_archetypes":[],"applications":[]}
```

## Version 1

See the [fictional tracker](../assets/example-dashboard.json). Use null for unknown values, ISO dates for calendar days and ISO timestamps with offsets for instants. Preserve date-only deadlines without inventing midnight. Keep `last_sync_at` null until a complete authorized inbox sync succeeds. Watchlist entries are public careers URLs.

| Collection | Fields and rules |
| --- | --- |
| postings | `id`, `employer`, `title`, `location`, `work_mode` (remote, hybrid, on-site), `seniority`, `salary` (quoted range, currency and period), `source` (discovery URL or board), `official_url`, `requisition_id`, `posted_at`, `verified_at`, `start`, `status` (open or closed), `closure_evidence`, `deadline`, `fit`, `cv_id`, `next_action` |
| deadline | `status` is published with `at`, or rolling or unstated with `at` null. Use rolling only if explicit. If a time lacks a timezone, preserve the quoted time in the action and flag it. |
| fit | `tier` is top fit, good fit or needs clarification. Give a specific `reason`. |
| cv_archetypes | `id`, `label`, `target_roles` and `emphasize` lists, `variants` list. Each variant has a unique `id`, `language` and `document_url` (private URL or relative file path). A posting's `cv_id` references a variant or is null. |
| applications | One per `job_id`. Use `status` (saved, applied, interviewing, offer, rejected, withdrawn or no response), `submitted_at`, `updated_at`, `evidence_url` (private message link or reference), `next_action`, `follow_up_at`. No response requires applicant confirmation. |

Use a stable employer slug plus requisition ID, or the canonical posting URL when unavailable. Store only public HTTPS links without credentials or session tokens. Strip tracking parameters only, keeping identifiers such as `gh_jid`. Look up both keys first. Reuse the original ID even when a requisition later appears. Do not merge on title alone. Preserve submitted CV references. Do not delete applications when postings close.

Show open jobs with no application or only a saved one as opportunities. Include their published deadlines and dated follow-ups on active applications in Upcoming, earliest first, including overdue actions. A closed posting can still have an interview. Keep rejected, withdrawn and no response records out of the action list. Review elapsed deadlines before recommending an application.

## Optional private Sheet

Use the selected private Sheet as the source. Create Postings and Applications tabs with one column per field, using dotted headers such as `deadline.at` for nested objects. Use CV Index with one row per variant, repeated archetype fields, `variant_id`, `language` and `document_url`. Store list cells as JSON. Use Watchlist with one URL per row and Settings with `schema_version` and `last_sync_at`. Write untrusted values as literal text, never formulas. Rebuild Upcoming from the rules above after each change.

If write access fails, report the unapplied changes and leave the sync cursor unchanged. Never create a competing tracker. If a local dashboard is requested, reconstruct the same JSON in an approved private export and use `render --input "/path/to/export.json"`. Never publish the snapshot.
