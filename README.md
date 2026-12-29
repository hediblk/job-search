# Job Search

Find openings on employer sites, compare them against your requirements, and keep track of what to do next. Job Search is an agent skill for internships, career changes and experienced hires. It works with local files and includes an offline dashboard.

> Find backend roles open to people based in Canada. I have five years of Python experience and can't relocate. Verify the postings, show me which requirements I meet, and flag anything you can't confirm.

The skill checks eligibility before ranking jobs. It can draft a tailored resume, cover letter or referral note. You review the drafts and submit applications yourself.

## Install

Choose one option. If you are unsure, start with the agent skill. Start a new session after installing.

### Agent skill

With Node.js and npm installed, run this in the workspace where you want the skill. Select your agent if prompted.

```sh
npx skills add hediblk/job-search --skill job-search
```

For a manual install, download [job-search.zip](https://github.com/hediblk/job-search/releases/latest/download/job-search.zip) and extract the `job-search` folder into your agent's skills directory. Keep `SKILL.md`, `assets/`, `references/` and `scripts/` together.

### Codex CLI

```sh
codex plugin marketplace add hediblk/job-search
codex plugin add job-search@hediblk-jobs
```

Start with `$job-search` and describe what you need.

### Claude Code

```sh
claude plugin install job-search --marketplace hediblk/job-search
```

Or run `/plugin marketplace add hediblk/job-search` and then `/plugin install job-search@hediblk-jobs` inside Claude Code. Invoke `/job-search:job-search` or describe your search.

### Update or uninstall

Use the same method you installed with. Restart the agent afterward.

| Installation | Update | Uninstall |
| --- | --- | --- |
| Agent skill | `npx skills update job-search` | `npx skills remove job-search` |
| Codex | `codex plugin marketplace upgrade hediblk-jobs` then `codex plugin add job-search@hediblk-jobs` | `codex plugin remove job-search@hediblk-jobs` |
| Claude Code | `claude plugin marketplace update hediblk-jobs` then `claude plugin update job-search@hediblk-jobs` | `claude plugin uninstall job-search@hediblk-jobs` |
| Manual | Replace the installed skill folder with the latest ZIP contents | Remove that skill folder |

Existing version 1 trackers keep their IDs. Ask the agent to check your tracker and regenerate the dashboard after upgrading. Older applications show the sent resume as unconfirmed until you identify it. If validation flags duplicate listings or a date, review that record before saving. Uninstalling leaves private records and scheduled tasks in place.

## Start a search

1. Tell the agent what you want and what would rule a job out. Share a resume or a few project notes. Choose a one-off answer, local records or a private Google Sheet.
2. Ask for a scan. The agent looks for direct postings, checks dates and flags uncertain requirements. [See a sample shortlist](skills/job-search/assets/example-shortlist.md).
3. Tell it when you apply or ask it to reconcile authorized recruiting emails. Ask for the dashboard to see deadlines and follow-ups.

Try these prompts separately or as a sequence.

- "Find summer data internships in Toronto. I graduate in May and won't return to school. Exclude placements that require another term."
- "Compare this posting with my resume. Draft a 200-word cover letter using only the work I can back up."
- "I applied to the second role today. Save the exact resume I used and remind me to follow up next Friday."
- "Use this interview invite to prepare five likely questions. Ask them one at a time."
- "I have an interview on January 6 at 2 pm Toronto time. Remind me on January 5 to prepare. Show both dates."
- "Dismiss this job so I don't see it on future scans."
- "I applied to Pine Track last week. The listing is gone. Track the application without a link."

## Dashboard

![Fictional search with three roles, fit explanations, deadlines and next actions](docs/dashboard.png)

[Download the example dashboard](https://github.com/hediblk/job-search/releases/latest/download/example-dashboard.html) and open it locally. Everything in the example is fictional. To see your own records, choose **Open tracker file** and select your tracker JSON. The dashboard reads the file in your browser. It makes no network requests until you follow a job link.

Upcoming counts each event separately. The demo uses a fixed date so its deadlines stay meaningful. Opening your own tracker switches to the current date.

The default workspace is `~/.job-search/`. It contains `profile.md`, `tracker.json`, `cv/`, `drafts/` and, after rendering, `dashboard.html`. The update helper keeps one backup in `tracker.previous.json`. Keep this folder private. Anyone with a copy of a rendered dashboard can read the included records. The file omits inbox links and CV paths. To remove local records, delete the workspace after saving anything you want to keep. Disable any scheduled tasks separately.

## Preview a tracker update

The local helper can check a complete candidate before saving. Run these commands from `skills/job-search`, using a private file outside the repository and the revision from before the edit.

```sh
python3 scripts/tracker.py check
python3 scripts/tracker.py preview --input ~/.job-search/candidate.json --expected REVISION
```

Preview reports change counts without writing a file. It flags stale edits, older receipts that would undo a later application stage, lost submission history and an earlier inbox sync time. The [update guide](skills/job-search/references/tracker.md) explains how to apply a reviewed candidate and refresh the dashboard.

## Recover a missing or damaged tracker

Run `python3 scripts/tracker.py recover` to check the local backup and see its record counts. This first step leaves all files untouched. Review the backup privately because the latest edits may be missing. The [recovery guide](skills/job-search/references/tracker.md#recover-from-a-backup) explains how to confirm the restore, keep the damaged copy and check the result. Recovery refuses to replace a valid tracker.

## What you need

| Task | Required access |
| --- | --- |
| Review a posting, draft an application or practice interviews | A skill-compatible agent and the relevant text or files |
| Check live openings | Web access or public board requests. Blocked sources are reported as gaps. |
| Store and display a local search | A private writable folder and a browser. Python 3.9+ automates setup, validation and rendering. |
| Reconcile email or use Sheets | Optional authorized mailbox or spreadsheet access. Manual updates work without connectors. |
| Run recurring scans | A host scheduler with access to the same private workspace and sources |

Your agent may ask for permission to use the network or write to your private folder. On Windows, try `py -3` in place of `python3`. The plugin includes no account connections or background services. Your agent processes the data you share under its own settings. Check the employer's official site before sharing personal details.

## Run the helpers yourself

From a repository checkout, these commands check a fictional tracker and generate a local demo. The last command reads a public board and prints matching leads for verification. Substitute the slug from an employer's careers page.

```sh
cd skills/job-search
python3 scripts/tracker.py check --input assets/example-dashboard.json
python3 scripts/tracker.py render --input assets/example-dashboard.json --home ./demo
python3 scripts/boards.py greenhouse stripe --match engineer
```

The helpers use the Python standard library. See the [board guide](skills/job-search/references/scan.md) for Lever and Ashby and instructions for checking Workday manually in a browser, and the [tracker reference](skills/job-search/references/tracker.md) for the data format. Run `python3 -m unittest discover -s tests` from the repository root for offline tests.

## Testing the skill

[Acceptance scenarios](tests/scenarios.md) cover eligibility, untrusted listings, replayed receipts and application history. For the browser checks, install Chrome and run `npm install --no-save --ignore-scripts playwright-core@1.66.1` in a development checkout, then `node tests/dashboard.cjs`. The installed skill needs no JavaScript packages.

[MIT license](LICENSE)
