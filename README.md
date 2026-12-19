# Job Search

Find openings on employer sites, compare them against your requirements, and keep track of what to do next. Job Search is an agent skill for internships, career changes and experienced hires. It works with local files and includes an offline dashboard.

> Find backend roles open to people based in Canada. I have five years of Python experience and can't relocate. Verify the postings, show me which requirements I meet, and flag anything you can't confirm.

The skill checks eligibility before ranking jobs. It can draft a tailored resume, cover letter or referral note. You review the drafts and submit applications yourself.

## Install

Choose one option. Start a new session after installing.

### Agent skill

Run this in the workspace where you want the skill. Select your agent if prompted.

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

## Start a search

1. Tell the agent what you want and what would rule a job out. Share a resume or a few project notes. Choose a one-off answer, local records or a private Google Sheet.
2. Ask for a scan. The agent looks for direct postings, checks dates and flags uncertain requirements. [See a sample shortlist](skills/job-search/assets/example-shortlist.md).
3. Tell it when you apply or ask it to reconcile authorized recruiting emails. Ask for the dashboard to see deadlines and follow-ups.

Try these prompts separately or as a sequence.

- "Find summer data internships in Toronto. I graduate in May and won't return to school. Exclude placements that require another term."
- "Compare this posting with my resume. Draft a 200-word cover letter using only the work I can back up."
- "I applied to the second role today. Save the exact resume I used and remind me to follow up next Friday."
- "Use this interview invite to prepare five likely questions. Ask them one at a time."

## Dashboard

![Fictional search with three roles, fit explanations, deadlines and next actions](docs/dashboard.png)

[Download the example dashboard](https://github.com/hediblk/job-search/releases/latest/download/example-dashboard.html) and open it locally. Everything in the example is fictional. To see your own records, choose **Open tracker file** and select your tracker JSON. The dashboard reads the file in your browser. It makes no network requests until you follow a job link.

The default workspace is `~/.job-search/`. It contains `profile.md`, `tracker.json`, `cv/`, `drafts/` and, after rendering, `dashboard.html`. Keep this folder private. Anyone with a copy of a rendered dashboard can read the included records. The file omits inbox links and CV paths. To remove local records, delete the workspace after saving anything you want to keep. Disable any scheduled tasks separately.

## What you need

| Task | Required access |
| --- | --- |
| Review a posting, draft an application or practice interviews | A skill-compatible agent and the relevant text or files |
| Check live openings | Web access or public board requests. Blocked sources are reported as gaps. |
| Store and display a local search | A private writable folder and a browser. Python 3.9+ automates setup, validation and rendering. |
| Reconcile email or use Sheets | Optional authorized mailbox or spreadsheet access. Manual updates work without connectors. |
| Run recurring scans | A host scheduler with access to the same private workspace and sources |

The plugin includes no account connections or background services. Your agent processes the data you share under its own settings. Check the employer's official site before sharing personal details.

## Run the helpers yourself

From a repository checkout, these commands check a fictional tracker and generate a local demo. The last command reads a public board and prints matching leads for verification. Substitute the slug from an employer's careers page.

```sh
cd skills/job-search
python3 scripts/tracker.py check --input assets/example-dashboard.json
python3 scripts/tracker.py render --input assets/example-dashboard.json --home ./demo
python3 scripts/boards.py greenhouse stripe --match engineer
```

The helpers use the Python standard library. See the [board guide](skills/job-search/references/scan.md) for Lever, Ashby and Workday, and the [tracker reference](skills/job-search/references/tracker.md) for the data format. Run `python3 -m unittest discover -s tests` from the repository root for offline tests.

[MIT license](LICENSE)
