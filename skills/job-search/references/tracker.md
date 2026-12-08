# Store records and show the dashboard

Use a private Google Sheet for a Sheets setup or private JSON for a local setup. Use one writable source for each record. A dashboard reads a snapshot of those records and can be omitted. Keep generated records, CVs, receipt links, and the applicant's profile in their private workspace.

| Records | Fields |
| --- | --- |
| Postings | `id`, `employer`, `requisition_id`, `title`, `location`, `official_url`, `status`, `verified_at`, `start`, `deadline`, `fit`, `cv_id`, `next_action` |
| CV archetypes | `id`, `label`, `target_roles`, `emphasize`, `variants` with `id`, `language`, and `document_url` |
| Applications | `job_id`, `status`, `submitted_at`, `evidence_url`, `next_action`, `follow_up_at` |

Key postings by employer and requisition ID or canonical URL. Use the same `job_id` across application updates. Keep `fit` as a tier and reason. Keep `deadline` as a status (`published`, `rolling`, or `unstated`) and an optional date or timestamp. Keep dates in ISO 8601 format. Use `null` for unknown fields.

In Sheets, create **Postings** and **Applications** tabs and an **Upcoming** view for published deadlines and application follow-ups. Keep the CV index in the applicant's private workspace. For an optional local or private hosted dashboard, export the watchlist, postings, CV index, and applications using the [example snapshot](../assets/example-dashboard.json). Refresh the snapshot after a successful scan or sync when the dashboard is enabled.
