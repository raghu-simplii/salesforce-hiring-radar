# Refresh runbook

How the Salesforce hiring radar gets refreshed. Written 2026-11-12, after the
scan had been stopped for 57 days without anyone noticing.

## Why this file exists

Every one of the ~168 refresh commits was produced by hand in a chat session.
Nothing in this repo runs on a schedule — there is no GitHub Action, no cron, no
scraper. When the chat sessions stopped on 2026-09-16, the scan stopped too, and
the page kept serving Sep 16 data under a "scans every day" reputation until
November. The method lived only in those sessions. It lives here now.

## Where the data actually is

All page data is **embedded in `index.html`** as JavaScript constants. There is
no build step and no runtime fetch.

| Constant | Line (approx) | Feeds | Count at last refresh |
|---|---|---|---|
| `DATA` | ~1089 | Overview, Companies, Hit board | 578 hits |
| `STAFFING_LEADS` | ~14279 | US Staffing Leads tab | 36 leads |
| `STAFFING_CONTACTS` | ~14785 | Staffing Leads Contacts tab | 114 contacts |

`config.json` holds the 17 tracked companies and the scan window. It is read by
a refresh run, **not** by the page.

`data.json` is stale and unused — it last moved on 2026-08-18 while the page
moved on past it. Do not trust it; do not wire anything to it.

### Key fields

`DATA.hits[]` — `author_company`, `post_date`, `post_url`, `post_text_excerpt`,
`roles[]`, `location`, `source_type`, `company_key`, `is_salesforce`, `still_open`.

`STAFFING_LEADS[]` — `title`, `company`, `location`, `source`, `url`,
`posted_date`, `seniority_guess`, `size_band`, `why_included`.

`DATA.end_date` drives the freshness banner (below). Always set it to the real
scan date.

## Sources, and what each one costs to reach

This is the part that decides whether a refresh is even possible from where you
are sitting.

| Source | From a cloud session | From a logged-in browser |
|---|---|---|
| LinkedIn | **Blocked.** 403 at the network layer; `robots_disallowed` to any fetch tool | Works |
| ZipRecruiter | **Blocked.** `robots_disallowed` | Works |
| Indeed | Works | Works |
| Company careers pages | Mixed — many are JavaScript-rendered and return a shell with no listings | Works |

LinkedIn supplies most of Tab 1. **A refresh run with no browser cannot rebuild
this page.** It can top up Indeed-sourced staffing leads and little else. If you
find yourself without browser access, say so and stop — do not publish a partial
scan under a fresh date, because that hides the gap instead of showing it.

The working path is a browser already signed in to LinkedIn, driven through the
Claude desktop app on Raghu's laptop. That is the "built-in hack" — not a
bypass, just a real session doing what a person's session may do.

## Running a refresh

1. Clone the repo. Read `config.json` for the company list and window.
2. For each of the 17 companies: LinkedIn company jobs + the careers page named
   in config. Apply that company's `keyword`, `role_include_examples` and
   `role_exclude`. `it_only` is true globally — IT / software / Salesforce /
   data / cloud / QA only, no business roles.
3. Re-verify existing hits. A posting is dropped only when the JD is **gone**.
   Treat HTTP 429 / authwall / rate limit as *blocked*, never as closed — the
   existing `why_included` notes follow this rule and it matters, otherwise a
   bad afternoon of rate limiting silently deletes live roles.
4. For Tab 2: US mid-market, junior/admin Salesforce titles, direct employers
   only (filter out agencies), prefer under ~2k employees and cap at ~5k.
   Deliberately excluded: senior and specialized titles, IT services firms,
   large enterprises.
5. Rewrite the three constants in `index.html`. Set `DATA.scanned_at`,
   `scanned_at_display`, `end_date`, `end_date_display` and the window.
6. Verify before publishing — see below.
7. Commit in the established style:
   `YYYY-MM-DD hiring radar refresh: N IT hits (+/-D), staffing M`

## Verify before publishing

Open the rendered page and confirm: both tabs populate, the posted-date chips
(1/3/7/14/30 days) filter correctly, counts match the commit message, and the
freshness banner has cleared. Spot-check several listings against their live
URLs.

**Never invent a posting.** Every row must trace to a real listing someone can
open. The page's own empty states say "No posts were invented" — honour that. A
thin honest scan beats a padded one, and a padded one is worse than no refresh
at all because it cannot be told apart from a good one later.

## The freshness banner

`renderStaleBanner()` in `index.html` compares `DATA.end_date` to today:

- 0–3 days — hidden
- 4–13 days — amber, "Data is ageing"
- 14+ days — red, "Do not work this list as current"

This exists so a stopped scan is visible on the page itself rather than
depending on someone noticing a date. Do not remove it, and do not set
`end_date` to anything other than the real scan date to quiet it.

## Known gaps

- No automation. A scheduled run needs the laptop online with the desktop app
  running, and needs push rights to this repo.
- Push is not available from an arbitrary cloud session — the repo has to be in
  that session's authorized set.
- `~/work/refresh-2026-10-07-pm` on the laptop suggests an Oct 7 refresh was
  started and never committed. Worth a look before the next run.
- `data.json` should be deleted or regenerated; right now it is a trap.

## What the 2026-11-15 refresh actually did

Recorded so the next run can repeat it instead of rediscovering it.

- **Source:** LinkedIn only, through the signed-in Chrome on Raghu's laptop.
  Careers pages, ATS pages and employee/company posts were not rescanned.
- **Search:** `linkedin.com/jobs/search/?f_C=<company id>&f_TPR=r2592000&sortBy=DD&geoId=<geo>`,
  paged with `&start=25,50,…` until a page comes back empty. Add
  `keywords=Salesforce` for the Salesforce-only pass. Geo ids: India
  `102713980`, United States `103644278`, United Kingdom `101165590`. A
  search with no location silently defaults to the viewer's home metro.
- **Company ids (`f_C`):** Persistent 5034, Birlasoft 4661, Acuity 30242966,
  Ciklum 9183, Carrier 12991711, Randstad 2327, Merkle 7947, Tachyon 2604933,
  Liberty 40956, InfoVision 282692, Lloyd's List 1565913, Copeland 92634982,
  ORS Nasco 861425, Zinnia 87226390, Marlabs 11350. Syfter and Mouri Tech
  exposed no id on their jobs page and were not scanned.
- **Reading results:** each card is `[role="button"][componentkey^="job-card-component-ref-<jobId>"]`;
  the job URL is `linkedin.com/jobs/view/<jobId>`. Only the card was read
  (title, location, posting age) — job pages were not opened.
- **Raw output:** `scans/linkedin-2026-11-15.txt`, one row per card.
- **Filtering:** "Diversity Opportunities" placeholders dropped; business
  roles dropped by title; for non-IT companies (Acuity, Copeland, Carrier,
  ORS Nasco, Zinnia, Lloyd's) a title must show an IT signal to stay.
  `is_salesforce` is true when the title names a Salesforce skill or the
  job came back from the `keywords=Salesforce` search.
- **Dates:** LinkedIn shows age ("3 days", "2 weeks"), not a date. Days are
  exact; weeks and "1 month" are approximate and marked so in
  `date_confidence`.
- **Zero results on LinkedIn in the last 30 days:** Randstad (India), Merkle
  (India), Liberty Personnel, Lloyd's List (IT roles), Ciklum India/UK.
- **Staffing leads (Tab 2), same day:** LinkedIn US searches for
  `"salesforce administrator"`, `junior salesforce administrator`,
  `associate salesforce administrator` and `"salesforce admin"` (last 30 days,
  newest first), plus ZipRecruiter `jobs-search?search=…&days=30` read through
  the same Chrome. Raw rows: `scans/staffing-linkedin-2026-11-15.txt` and
  `scans/staffing-ziprecruiter-2026-11-15.txt`.
- **Staffing filters:** title must name Salesforce/CRM at admin, analyst,
  specialist or support level; senior, lead, developer, architect and manager
  titles dropped; staffing agencies dropped by name; company size checked with
  ZoomInfo's free company search (cap 5,000). Leads whose size ZoomInfo could
  not confirm are kept and marked "Size unverified".
- **Indeed is not in the scan.** It showed a human-verification check in Chrome
  and refused direct fetches the same day. Do not try to get past the check.
- **ZipRecruiter cards carry no posting date**, so those leads have a blank
  `posted_date` and only appear in the 30-day view.
- **Not refreshed:** `STAFFING_CONTACTS` — still the 2026-09-16 ZoomInfo pull
  for the earlier leads. `DATA.contacts_end_date` drives an amber banner
  saying so; `DATA.staffing_end_date` does the same for the leads.

## 2026-12-02 refresh

Same method as 2026-11-15, one session, raw rows in
`scans/linkedin-2026-12-02.txt` (company and staffing searches together;
staffing rows are tagged `SL-`) and `scans/staffing-ziprecruiter-2026-12-02.txt`.
Indeed still not scanned. Contacts tab still the 2026-09-16 pull.

Parsing note: some titles and company names contain `|`, which is also the
column separator. Rows with more than six fields are re-split around the
known tracked-company name.

## Scheduled refresh (every 2 days)

A scheduled task on Raghu's account runs this every second day. It needs
Raghu's laptop awake with Chrome open and signed in to LinkedIn and GitHub. If
Chrome is unreachable it stops and says so — it never publishes a partial scan.

The steps it follows, using the files in `tools/`:

1. Clone the repo (read-only is fine). Read this file.
2. In Chrome, open a LinkedIn jobs tab, install `tools/harvest.js`, clear
   `radar`, and run every search in `tools/searches.json`, paging each until a
   page returns 0 cards. Then the ZipRecruiter searches with the `zg` harvester.
3. Copy the rows out (textarea on `linkedin.com/robots.txt`, select all, copy)
   and commit them through GitHub's web editor as
   `scans/linkedin-YYYY-MM-DD.txt` and `scans/staffing-ziprecruiter-YYYY-MM-DD.txt`.
4. Pull, then run
   `python3 tools/build_hits.py DATE scans/linkedin-DATE.txt hits.json` and
   `python3 tools/build_leads.py DATE scans/linkedin-DATE.txt scans/staffing-ziprecruiter-DATE.txt leads.json`.
5. For any company `build_leads.py` lists as NEEDS SIZE CHECK: ZoomInfo free
   company search. Add it to `tools/company_sizes.json` — under `sizes` if it
   is a direct employer, under `excluded` if it is an agency, IT-services firm,
   government body or over 5,000 staff. Re-run step 4.
6. For lead companies with no contacts (`splice.py` prints them), ZoomInfo free
   contact search, 1–3 IT / Salesforce / revenue-ops leaders each, written to a
   TSV of company, name, title. **Never redeem or enrich — those spend credits.**
7. `python3 tools/splice.py DATE hits.json leads.json contacts.tsv`, render the
   page with Playwright, check both tabs and the banner, then upload
   `index.html`, `config.json` and `tools/company_sizes.json` through GitHub's
   upload page and confirm the live site shows the new date.
