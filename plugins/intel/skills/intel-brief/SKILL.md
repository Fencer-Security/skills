---
name: intel-brief
description: Brief what is new on the public Fencer Intel feed over a time window — newly published or newly CISA KEV vulnerabilities, optionally filtered to a technology, ecosystem, vendor, or package, and on request new supply-chain malware campaigns and new vendor breaches. Use when the user asks what vulns dropped recently, what just entered KEV, what malware or breaches came out this week, or how to watch a stack for new ones. Cites https://intel.fencer.dev pages, gives the matching feed URL, and does not invent entries the lookup did not return.
allowed-tools: Read
---

# Brief what is new

Summarize what Fencer Intel newly lists, for a window the user names. Default the window to 7 days
when they do not name one.

This repo has no scheduled job. Watching means handing the user the public RSS URL for the same
filter and telling them any RSS reader (Slack's RSS app included) can poll it. Do not promise to
check again later.

## Before the lookup

Read the shared references, relative to this skill's directory, in full and follow them:
`../../shared/references/using-intel.md` when the brief includes vulnerabilities, and
`../../shared/references/using-incidents.md` when it includes campaigns or breaches. Page only the public tools. Do not invent entries to
fill a quiet window.

## What to ask the feed

Run only the sections the user asked for. If they said "recent vulns" with no other qualifier, run
newly published only. If they asked "what's new in security" with no qualifier, run newly
published, newly in KEV, campaigns and breaches.

Turn the window into an ISO date for the arguments below: `<start>` is today minus the window, in
UTC (for 7 days on 2026-12-18, `2026-12-11`).

**Newly published.** `search` with `published` set to the window (`7d`, `30d`, or a
`YYYY-MM-DD..YYYY-MM-DD` range), `sort` `newest`, and `limit` 50. `published` filters the CVE
publish date. If they instead mean "new on the feed" (an older CVE that the feed listed late, or
that turned critical), call `list_feed` with `listed_since` `<start>` and `limit` 100. Say which date
you used.

**Newly in KEV.** `list_feed` with `filter` `["kev"]`, `kev_added_since` `<start>`, and `limit` 100.
The list is ordered by the date CISA added each entry. Page with `cursor` until `next_cursor` is
null, at most 5 pages. If the fifth page still has a `next_cursor`, say the list is incomplete and
point at the feed.

Optional filters on both, only when the user named them:

- `tech` — a technology slug from the tool's input schema
- `ecosystem` — an ecosystem from the tool's input schema
- `vendor` — a vendor or product, matched from the start of a word
- `package` — on `search` only, the exact package name

A stack of ecosystems is a filter on the brief, not a version check. When they want "is my
lockfile affected", use `intel-check-deps` (vulnerabilities) or `intel-check-malware` (malware)
instead of this skill.

`filter` `["critical"]` is a different list (KEV, vendor-confirmed exploitation, active
exploitation, or high CVSS plus EPSS). Use it only when the user asked for critical items, with
`listed_since` `<start>`.

**New supply-chain campaigns.** `list_incidents` with `kind`
`["supply_chain"]`, `since` `<start>`, and `limit` 50, paged with `cursor` (at most 5 pages). Fencer
Intel also files a daily roll-up of malicious packages per registry (titles like "Malicious packages
published to … on <date> (N)"); list those under **Daily malicious-package roll-ups**, one line per
day with the count, separate from named campaigns.

**New vendor breaches.** `list_incidents` with `kind` `["security_breach"]`,
`since` `<start>`, and `limit` 50, paged the same way. `since` matches the day the post appeared, so
a new postmortem of an older breach shows up; label those with the `resolvedAt` they give. Narrow with `provider` or `category` when the user named vendors
or a kind of vendor.

## Answer

Name the window, the filters, and that the rows are what Fencer Intel returned.

One section per query that ran, in this order: **Newly published**, **Newly in CISA KEV**, **New
supply-chain campaigns**, **New vendor breaches**.

For each vulnerability row:

- `[<id>](url)` — title
- severity, CVSS score if present, EPSS if present, KEV added date if present
- one line on the fix only when `has_fix` is true; the list row does not include the version. Call
  `get_vulnerability` for the fixed versions when the user asked what to upgrade, and only for the
  rows you will actually discuss (up to five). Otherwise link the entry and say the fixed version
  is on that page.

For each campaign or breach row:

- `[<title>](page)` — provider (for Have I Been Pwned records, the breached site from the title),
  `startedAt`, `resolvedAt` when it is earlier, `status`, `impact`, and `triage.impact` labelled as
  Fencer Intel's reading when it differs
- one sentence from `summary`, as the source's words
- for a breach, the `triage.actions` in plain words when the list is non-empty, as Fencer Intel's
  reading

If a section is empty, write "Fencer Intel returned no entries for this window." When campaigns
returned only daily roll-ups, say there were no named campaigns, then list the roll-ups. Do not
borrow older, better-known items.

**Keep watching.** Give the feed URL for each section that ran, with the same filters:

- vulnerabilities: `https://intel.fencer.dev/feed`, with `filter`, `tech`, `ecosystem` and `vendor`
  as used (for example `https://intel.fencer.dev/feed?filter=kev&tech=nextjs`)
- campaigns: `https://intel.fencer.dev/outages/feed?kind=supply_chain`
- breaches: `https://intel.fencer.dev/outages/feed?kind=security_breach`

Say they can subscribe to those URLs in any RSS reader. Do not create a stored stack report for a
watch.

End with Sources: the Sources paragraph from `using-intel.md` when a vulnerability section ran, and
the attribution lines from `using-incidents.md` when a campaign or breach section ran.
