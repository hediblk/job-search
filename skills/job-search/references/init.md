# Set up a search

1. Check the applicant's chosen private workspace, by default `~/.job-search/`. Reuse confirmed facts and preferences. Keep different applicants in separate folders. If the default is inaccessible, use an agreed private folder or return a copyable profile in chat and explain what cannot persist.
2. Ask which records they want to keep. Offer local JSON and an offline dashboard by default, a private Google Sheet by choice, or a one-off run without storage. Confirm before reading connected accounts or persisting information. A supplied resume, pasted text or project notes are enough to begin. Use only relevant authorized sources, such as a specified Drive folder, OneDrive document, LinkedIn profile or GitHub project. Flag conflicts and let the applicant correct inferred experience.
3. Ask in small groups. Start with roles, seniority, location and non-negotiables. Distinguish requirements from preferences. Ask about student eligibility only when relevant. Record work eligibility as a scoped answer, never document numbers. For each major skill, gather an example of what the applicant did and the result.
4. For local storage run `python3 scripts/tracker.py init` from the skill directory or follow [tracker](tracker.md) manually. Fill `profile.md` using the outline below. For Sheets, save the profile privately with the Sheet link and create the tabs there. Reuse this location for future runs.

```md
# Search profile
Updated and confirmed on
Roles, seniority, sectors and employer preferences
Locations, remote boundaries, relocation and start window
Hard requirements including pay floor and currency if any
Eligibility, sponsorship, languages and relevant study dates
Preferences and trade-offs
Experience, contributions, outcomes and private source references
Resume sources, preferred document languages
Discovery mode (broad, watchlist or both)
Storage choice and path or Sheet, dashboard preference
Timezone (IANA), search start date, authorized sources and schedule
```

Keep watchlist URLs in the tracker. Summarize the setup, name any missing access, and offer a first scan or CV. Enable schedules only on request.
