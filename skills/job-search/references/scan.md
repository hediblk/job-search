# Find and rank openings

Load the profile, [tracker](tracker.md), CV index and existing applications. Establish the search date, allowed locations, titles and synonyms, hard constraints and source scope. If the web is unavailable, work from supplied listings, label verification pending and give exact searches to run. Never claim live coverage from pasted text.

## Find leads

- For a watchlist, visit every configured careers page. Starting with a company name, find its official domain independently and follow Careers or Jobs from the site footer. Follow its hiring system link and record the board identifier from that URL. Verify the company, especially for common names. Never guess a board based on a brand.
- For broad discovery, combine one title family, a location or permitted remote region and a skill. Repeat with adjacent titles and local-language variants. Try LinkedIn Jobs, Indeed, the relevant public job bank, sector boards and campus boards where authorized. Use results as leads. Trace each back to the employer.
- Try queries like `("data intern" OR "analytics co-op") Toronto SQL site:job-boards.greenhouse.io`, `site:jobs.lever.co "platform engineer" "Canada"`, `site:jobs.ashbyhq.com "customer success" "EMEA"`, `site:myworkdayjobs.com "registered nurse" Ottawa` and `site:example.com careers "product manager"`. Search older `boards.greenhouse.io` links too. Rerun without restrictive keywords when results are thin.
- If LinkedIn, Indeed or another source blocks access, use the title, employer and requisition in public search and visit the official listing directly. Respect access limits. Skip logins, challenges and throttled sources. List what failed or was only partially checked.

## Read public boards

When Python and network access are available, run `python3 scripts/boards.py greenhouse BOARD --match analyst` from the skill folder. Replace BOARD with the verified public slug. Use `lever`, `lever-eu` or `ashby` for the other providers. Omit `--match` for all listed titles or repeat it for alternatives. The helper returns leads only, never writes records and receives no applicant details. The term `intern` finds interns and internships without matching Internal Audit. Add co-op, placement or local terms separately.

Check every entry in `locations` and the country, workplace and remote fields. Never exclude on the primary location alone. Open the listing to verify eligibility. Preserve `posting_key` and check the canonical URL against older records. A requisition can cover several postings. Treat `created_at` as a creation date only. Use `posted_at` for publication dates when available.

Without the script, issue public GET requests or browse the same boards.

| Source | Read |
| --- | --- |
| [Greenhouse](https://developers.greenhouse.io/job-board.html) | `https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true`. Read `jobs`, `absolute_url`, `requisition_id` and `location.name`. The job post ID can differ from the requisition. An update is not the posting date. |
| [Lever](https://github.com/lever/postings-api) | `https://api.lever.co/v0/postings/{site}?mode=json`. Use `api.eu.lever.co` for EU boards. Read `text`, `categories.location` and `hostedUrl`. If paginating, advance `skip` by the returned count until exhausted. |
| [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) | `https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true`. Use listed jobs only, `jobUrl`, `publishedAt`, workplace and compensation fields. Verify regional ranges. |
| Workday | Open the employer's public tenant and career site. Search each title, apply relevant location filters, page through results, and capture the job detail URL and requisition code. |

## Verify and decide

1. Confirm the specific job is accepting applications on the employer or linked hiring site. Read the description, location restrictions, dates and application instructions. Record the source, canonical URL and time checked. Exclude unverified leads from confirmed results. A stale snippet, generic careers redirect, block or disappearance alone cannot close an existing posting. Record explicit closure evidence or a confirmed expired cutoff. Keep application history separate.
2. Check required authorization or sponsorship, region even for remote jobs, on-site days, start and term, enrollment or graduation window, language, credentials, mandatory experience and applicant deal-breakers. A confirmed conflict excludes the role. A material unknown goes to `needs clarification` with one precise question. Missing salary matters if the applicant has a hard floor. Treat preferred skills as preferences.
3. Compare the two most important duties with confirmed experience. `top fit` needs evidence for both, all hard checks clear and no significant preference trade-off. `good fit` needs clear hard checks and evidence for at least one core duty, with a named gap or preference trade-off. Leave unrelated roles out. Cite the concrete match in the reason. Use projects and coursework for early careers, ownership and scope for experienced hires.
4. Example: a co-op requiring a return to school excludes a graduating applicant who will not return. An engineer who operated a production service and led migrations matches both duties of a platform lead job. If it also requires residency in an unspecified country, resolve that before ranking it highly.

## Report

[Upsert records and refresh the dashboard](tracker.md). Suppress dismissed jobs and all submitted or terminal applications from new recommendations. Group new top fits first, then good fits and open questions. Within groups prioritize approaching published deadlines, then recent postings. Show the link, location, evidence, relevant gap, deadline, exact CV variant and next action. Call out deadlines within seven days separately. Report sources checked, skipped sources and any uncertain closures, even with zero matches. See the [example](../assets/example-shortlist.md).
