# Using Fencer Intel: vulnerabilities

Read this before calling the vulnerability server. It is the contract for every skill in this plugin
that looks up a CVE, GHSA or OSV id, or checks dependencies.

Fencer Intel is a public feed. For vulnerabilities it merges the CVE List, GitHub advisories,
maintainer repository advisories, OSV, NVD, CISA KEV, ENISA EUVD, FIRST EPSS, Exploit-DB,
Metasploit, Anchore NVD corrections, public distro advisories, vendor CSAF advisories and VEX
statements, and Wordfence Intelligence into one entry per vulnerability. No account and no API key.

The same server also tracks malware campaigns, vendor breaches and outages. Those tools have their
own contract, `using-incidents.md`, in this same folder.

## MCP server

Name: `fencer-intel`, the Fencer Intel MCP server. No headers, no token. The plugin connects it; it
does not ship a server of its own.

Vulnerability tools, and the arguments recorded from `tools/list` on 2026-12-18:

- `search` — `q`, `severity`, `kev`, `exploited`, `tech`, `ecosystem`, `vendor`, `package`,
  `published`, `listed_since`, `kev_added_since`, `type`, `sort`, `limit`, `context`
- `get_vulnerability` — `id`, `context`
- `list_feed` — `filter`, `tech`, `ecosystem`, `vendor`, `listed_since`, `kev_added_since`, `limit`,
  `cursor`, `context`
- `check_stack` — `lockfile`, `filename`, `packages`, `context`
- `report_feedback` — `kind`, `message`, `id`, `tool`, `context`

Call those tools. A client may prefix the names (for example `mcp__fencer-intel__search`). Use the
prefixed tool this session actually exposes. Omit arguments you are not setting. Unknown arguments
are errors. The tool's input schema lists the legal values of `severity`, `tech`, `ecosystem`,
`type`, `sort` and `filter`; read them there rather than guessing. `limit` is an integer (`search` 1
to 50, `list_feed` 1 to 100). `kev` and `exploited` are booleans. Do not call the authenticated app
API or the admin API.

Dates:

- `published` on `search` is the CVE publish date: `2024`, `2024-05`, `2024-01-01`,
  `2024-01-01..2024-03-31`, `>=2024-01-01`, `<2024-01-01`, or a relative window such as `7d`.
- `listed_since` is an ISO date or timestamp. It keeps entries whose `listed` (the day the entry
  became news on the feed: its publish date, or later if it arrived late or turned critical later)
  is at or after it.
- `kev_added_since` is an ISO date or timestamp. It keeps entries CISA added to KEV on or after that
  UTC day, and orders the list by that date unless `listed_since` is also set.

`filter` on `list_feed` is `critical` or `kev`. `critical` means in CISA KEV, or the vendor's own
advisory says it is exploited, or CISA SSVC exploitation `active`, or CVSS 9+ in a listed technology
(WordPress plugins and themes excepted; WordPress itself counts), or CVSS 7+ with EPSS >= 0.1.

`context` is optional on every tool, and sharing it is opt-in. Leave it unset unless the user has
told you to share it in this session. Fencer Intel records a shared `context`, with the call's
arguments, for its usage analytics. When the user has opted in, say why you are calling in general
terms ("triaging a CVE for a customer") and leave out names, company names, hostnames and anything
else that identifies someone.

`check_stack` reads a lockfile or SBOM (`lockfile` plus `filename`) or exact versions (`packages`,
each with `ecosystem`, `name` and `version`). The tool description lists the lockfile formats it
reads. The text is sent to Fencer Intel and the call does not store a report. Say that once before
the first `check_stack` call. A file read from the workspace is sent only when the user asked for
this lookup. Never create a stored public stack report unless the user explicitly asks for one.

`report_feedback` sends a report to the Fencer Intel team about wrong data, a missing vulnerability
or fix, or a tool that answered wrongly. Call it only when the user asks, or agrees after you
propose it. Say what you saw, where (the id, or the tool and arguments), what you expected, and a
source link. Never include secrets, lockfile contents or personal data: people read every report and
keep it for 365 days. Nobody replies. An error result means the report was not saved.

## If the MCP tools are not available

Stop and tell the user the `fencer-intel` server is not connected, and that the setup notes are in
the README of the Fencer skills repository on GitHub. Do not look the data up any other way: not on
another site, and not from memory.

## Do not invent data

Every id, score, date, package, and fixed version in the answer must come from a tool result in this
session. If `get_vulnerability` errors that Intel has no entry, or a search `total` is 0, say so and
stop. Do not fill the gap from memory, from another site, or from a previous conversation.

`search` may return `broader` suggestions. Those are further queries, not findings. Run one only
when it still answers the user's question, and label it as a broader query.

No matches means the feed found none. It does not mean the packages are safe.

## Flags to keep

- `malicious` (from `check_stack`) — a version published as malware, from GitHub's malware
  advisories or OpenSSF's MAL- reports. Say so first, before any vulnerability. Tell the user to
  remove it and to treat machines and CI runners that pulled it as compromised. Keep each item's
  `url` and `credit` with it, and link its `page`, the advisory's page on Fencer Intel.
- `unchecked` with reason `malware` — a malware advisory names the package with a range Intel cannot
  compare for that version. Say it may be malicious.
- `maintainerAdvisory.unreviewed` or a finding `unreviewed: true` — GitHub has not reviewed the
  maintainers' advisory. Say the affected versions are the maintainers' word.
- `provisional` — a vendor's advisory is the entry's only source and there is no CVE record yet. Say
  the details are that vendor's word alone.
- `inferredPackages`, or a finding `inferred: true` — no advisory lists the package. Say "probably"
  and that the match is low confidence. An `unchecked` item with reason `inferred`, `maintainer`, or
  `cve` may be affected; the feed could not decide the version.
- `withdrawn` — the record is withdrawn or rejected. Say that, and do not recommend a patch as if
  the vulnerability is live.
- Arch OS rows with `possible: true` — Arch's tracker has no introduced version. Say "may be
  affected".
- `unchecked` reason `derivative` — an Arch derivative (Manjaro, EndeavourOS, Garuda) was not
  matched. Say it was not checked.
- `subscription` on a distro fix (Ubuntu Pro, Debian ELTS, SUSE LTSS) — only that paid stream's
  subscribers get the fix. Say so.
- `eol` — the endoflife-date project says the version is out of support. That is not, by itself, a
  vulnerability.

## Distros the public feed does not publish

These advisories are stored for scanning only and are excluded from the public API, feeds, and MCP
tools. Never retrieve or display them, and never ask the user for an admin token or an Access JWT to
reach them:

Amazon Linux, Oracle Linux, Wolfi, Chainguard, Chainguard Libraries, Echo, MinimOS, Fedora, Photon
OS, Red Hat Hummingbird, SecureOS.

Public OS matching covers Debian, Ubuntu, Red Hat, SUSE, openSUSE, AlmaLinux, Rocky Linux, Alpine,
Azure Linux, Arch Linux and Docker Hardened Images, and only for the OS packages inside an SBOM
passed to `check_stack`. A release with no advisories on file comes back unchecked. Do not guess.

Nuclei templates and GitHub proof-of-concept repositories are not in the public feed. Do not add
them.

## Links

Every result carries the link to cite. Never build a link from an id, and never write an address
that is not in a tool result.

- A vulnerability you name is a markdown link to its `url` field. `search`, `list_feed` and
  `get_vulnerability` give it on each entry, and `check_stack` on each finding.
- A malicious package links to its `page`, with the advisory's own `url` beside it.
- When you tell the user how to keep watching, give the `feed` field: `list_feed` returns the RSS
  feed of the same `filter`, `tech`, `ecosystem` and `vendor`, and `check_stack` the feed of the
  packages it checked.

If a result has no link field, name the id without a link.

## Attribution

The public site requires this whenever you state facts from the vulnerability feed. End the answer
with the Sources paragraph. Copy it unchanged:

```text
Data from the CVE Program, the GitHub Advisory Database (CC BY 4.0), OSV, NIST NVD, CISA, ENISA, FIRST, OffSec, Rapid7, the Haskell, R Consortium, OCaml and Julia security advisory databases, Bitnami, Anchore, Debian, Red Hat (CC BY 4.0), SUSE, openSUSE, AlmaLinux, Rocky Linux, Canonical (Ubuntu), Alpine Linux, Microsoft (Azure Linux, MIT), Docker (Docker Hardened Images, Apache-2.0), the Arch Linux security team, CISA's ICS and IT advisories and Red Hat VEX (CC BY 4.0) under their respective terms; Ubuntu and Alpine fixes are CC BY-SA 4.0. This product uses data from the NVD API but is not endorsed or certified by the NVD. ATT&CK technique mappings by the MITRE Center for Threat-Informed Defense (Apache-2.0); © 2026 The MITRE Corporation, reproduced and distributed with the permission of The MITRE Corporation; ATT&CK® is a registered trademark of The MITRE Corporation. Ransomware groups from the Ransomware Vulnerability Matrix by BushidoUK, CC BY 4.0, reformatted per CVE. Maintainers' repository security advisories from GitHub: facts and a link only, the advisories stay with their authors on GitHub. Zero-day listings from Google Project Zero's 0day In-the-Wild tracker. End-of-life data from the endoflife-date project (MIT). WordPress plugin, theme and core data from Wordfence Intelligence, copyright Defiant Inc., under Defiant's licence, shown with each record's link and notice.
```

When the result includes these objects, copy `name`, `url`, and `attribution` (or the `copyright`
notice) verbatim next to the data they cover. Do not paraphrase them.

- `attack.credit` next to ATT&CK techniques
- `ransomware.credit` next to ransomware groups
- each `vendorAdvisories[].credit` next to that advisory
- `fixes.distros[].license` or `credit` next to that distro's fixes
- each `malicious[].credit` next to that malware advisory
- each `wordfence` record's `url` and `copyright` next to anything quoted from it

`check_stack` does not return the distro `license` objects. When you show Ubuntu, Alpine, or Azure
Linux fixes from a stack result, call `get_vulnerability` for that entry and attach its
`fixes.distros[].license` object to those fixes. If you cannot, name the licence (Ubuntu and Alpine:
CC BY-SA 4.0, Azure Linux: MIT) and the copyright holder (Canonical Ltd., Alpine Linux, Microsoft
Corporation), and say the fixes were normalised to fixed package versions per release.

Mention Fencer's paid product only when the user asks about ongoing monitoring of their
repositories. The feed attribution above is required either way.
