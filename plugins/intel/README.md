# intel

Public threat intel from [Fencer Intel](https://intel.fencer.dev), with short, cited answers.
Fencer Intel has four sections, all public and free, with no account and no API key:

- **Vulnerabilities**: CVE, GHSA and OSV records merged with CISA KEV, EPSS, public exploits, vendor
  advisories, Wordfence, and the distro advisories the site is allowed to display.
- **Malware**: malicious packages from GitHub and OpenSSF advisories, and the supply-chain campaigns
  behind them, with an exposure window per malicious version.
- **Breaches**: vendor breaches from disclosures, SEC 8-K filings, breach notices and Have I Been
  Pwned, with the actions each one asks of customers.
- **Outages**: live and past incidents at cloud and SaaS vendors, from their public status pages.

The plugin connects the hosted MCP server Fencer Intel already runs, `fencer-intel` at
`https://intel.fencer.dev/mcp`, which serves all four sections. It ships no server of its own: the
hosted one applies the public-data rules and the attribution the site requires, and a copy here
would drift from both.

## Skills

- **[`intel-triage`](skills/intel-triage/SKILL.md)** — One CVE, GHSA, or OSV id. Pulls the record,
  KEV, EPSS, severity, exploits, and fixed versions, then a short priority.
- **[`intel-check-deps`](skills/intel-check-deps/SKILL.md)** — A package list, lockfile excerpt, or
  SBOM. Looks up known vulns, malicious versions and fixed versions. This is a feed lookup, not a
  scanner.
- **[`intel-check-malware`](skills/intel-check-malware/SKILL.md)** — Did a malicious package or a
  supply-chain campaign (for example Shai-Hulud) reach these dependencies? Gives a verdict per
  version against each campaign's exposure window when you say when the packages were added.
- **[`intel-vendor-breaches`](skills/intel-vendor-breaches/SKILL.md)** — Security breaches at a
  vendor or a vendor list, and what each one asks customers to do (rotate credentials, review
  activity, update, change config), with any deadline.
- **[`intel-vendor-status`](skills/intel-vendor-status/SKILL.md)** — Is a vendor down right now,
  its open incidents and likely upstream cause, recent outages, and 90-day uptime.
- **[`intel-brief`](skills/intel-brief/SKILL.md)** — What is new over a time window: newly
  published or newly KEV-added vulns, and on request new campaigns and vendor breaches. Ends with
  the public feed URLs for keeping watch.

There is no scheduled watcher in this repo. The skills hand you the RSS feed that matches the
question, and a person can set up Slack, Teams, Discord, webhook or browser alerts at
https://intel.fencer.dev/alerts/new.

## Setup

Setup for Claude Code, Codex and other MCP clients is in the
[repository README](https://github.com/Fencer-Security/skills#setup).

## What gets sent

- A dependency or malware check sends the lockfile, SBOM, or package list to
  `https://intel.fencer.dev` to answer the lookup. Neither check stores a report. The skills create
  a stored public report only when you ask for one.
- A vendor check sends the vendor names you give, to answer the lookup.
- Fencer Intel uses anonymous usage analytics to improve the feed and these tools for the people who
  use them. Each MCP call is counted by tool name, MCP client, duration and error type. Calls are
  anonymous: no account, no person profile and no location from your IP address.
- Extra context is opt-in. Every tool takes an optional `context` note that says why it was called.
  These skills leave it empty unless you tell them to share it. When it is shared, Fencer Intel
  records it with the call's arguments, with personal data removed, to improve results.
- Beyond that, Fencer Intel keeps only the security and operational monitoring a public service
  needs, such as rate limits and error and abuse monitoring. Lockfiles, package lists and vendor
  lists are used only to answer the lookup; Fencer Intel never records them or a tool's answer.
- Feedback and vendor requests go to the Fencer Intel team only when you ask for them.

The server defines the tools and writes the responses the skills quote. CI checks the tool names and
arguments this plugin documents against a recorded `tools/list`. A running client uses the tools the
server returns when it connects.

## What this does not do

- It does not scan a network, a registry, a container image, or a machine. It checks only the
  lists you pass in.
- It does not look up a person's email or account in breach data.
- It does not show distro data the public feed excludes (Amazon Linux, Oracle Linux, Wolfi,
  Chainguard, Chainguard Libraries, Echo, MinimOS, Fedora, Photon OS, Red Hat Hummingbird,
  SecureOS). Those sources are not wired up. No admin token and no Access JWT.
- It does not treat "no incident on file" or "no match" as proof that a vendor or a package is
  safe.

## License

[Apache-2.0](../../LICENSE). Feed data stays under the terms named in each skill's Sources
section. "Fencer" is a trademark of Fencer; see [NOTICE](../../NOTICE).
