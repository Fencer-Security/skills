---
name: intel-check-deps
description: Look up known vulnerabilities, malicious versions, and fixed versions for a package list, lockfile excerpt, or SBOM on the public Fencer Intel feed. Use when the user pastes dependencies, a lockfile, or an SBOM and asks which vulns affect those versions, whether any of them is malware, or what to upgrade to. Sends that list to https://intel.fencer.dev. This is a feed lookup, not a full scanner. Cites https://intel.fencer.dev/<id> and reports an empty result when the feed returns no matches.
allowed-tools: Read
---

# Check dependencies against the public feed

This skill answers: for these exact versions, which entries does Fencer Intel already list, is any
version published as malware, and which versions does the feed say fix the rest?

It is a lookup. It does not build a call graph, check reachability, run a registry, or scan a host.
A package with no match is not certified safe.

## Before the lookup

Read `../../shared/references/using-intel.md`, relative to this skill's directory, in full and
follow it. In particular: do not invent matches, do not display the distros the public feed
excludes, never create a stored public report unless the user asks for one, and end with the Sources
paragraph.

`check_stack` sends the lockfile, SBOM, or package list to https://intel.fencer.dev. The call
does not store a public report. Say that once, before the first call. A file read from the
workspace is sent only when the user asked for this lookup.

## Input

Accept whichever the user gave:

- A lockfile or SBOM pasted as text, with its file name. The tool description lists the lockfile
  formats it reads; a GitHub Actions workflow or `action.yml` also works, and so do CycloneDX, SPDX
  and Syft JSON SBOMs.
- A list of exact versions: ecosystem, name, and version. Take the ecosystem values from the tool's
  input schema.

If they named a package without a version, say exact matching needs a version and offer
`intel-triage` or a `search` by `package` name instead. Do not guess the version from the
workspace unless they asked you to read a lockfile, and then pass that file's text through.

OS packages are checked only when they arrive inside an SBOM. Do not invent a distro advisory for a
bare package name.

## Steps

1. Call `check_stack`. Pass `lockfile` and `filename`, or pass `packages`. Do not pass both a
   file and a package list unless the user asked for both.
2. If the MCP tool is not connected, stop after the setup pointer in the shared reference. Do not
   send the file anywhere else.
3. Read `malicious`, `findings`, `os`, `unchecked`, `eol`, `wordfence`, and `other` from the
   result. Ignore keys you were not given.
4. For a finding you are going to describe beyond id, severity, and the fixed version in the
   stack result, call `get_vulnerability` for that id. That is where KEV detail, EPSS, distro
   `license` objects, and `credit` objects live. Skip the extra call when the stack row is enough
   and the user only asked for a list.

## Answer

State up front that this is a Fencer Intel lookup of the versions they supplied, not a scan.

**Malicious packages come first**, before any vulnerability, when `malicious` is non-empty. For each
item: the package, the version, the matched `range` when present, and a link to
`https://intel.fencer.dev/malware/<id>` with the advisory's own `url` beside it. Keep its `credit`
object verbatim. Then say plainly: remove that version, and treat every machine and CI runner that
pulled it as compromised (rotate the credentials it could reach). If the user wants to know whether
they pulled it inside a campaign's exposure window, hand off to `intel-check-malware`.

Sort language findings in this order, and keep the tool's order inside a group. A stack finding
carries `kev` as the date added when the entry is in CISA KEV (the key is absent otherwise), and
`epss` as a number; `get_vulnerability` returns `epss` as an object with `score`, `percentile` and
`date`. A stack finding does not carry the exploit list; claim a public exploit only when
`get_vulnerability` returned a non-empty `exploits` list, not from reference tags or the CVSS
vector.

1. `kev` is set
2. `critical` is true, or `epss` >= 0.1, or `severity` is `critical`
3. `severity` is `high`
4. the rest

For each finding:

- Link the canonical id to `https://intel.fencer.dev/<id>`.
- Show the package name and version that matched, and the `fixed` versions returned (both under
  the finding's `packages[]`).
- If `unreviewed` is true, say GitHub has not reviewed it.
- If `inferred` is true, say the package is only probable.
- If it carries a `wordfence` record, show its patched versions and keep its `url` and
  `copyright` notice with them.

Then, when those arrays are non-empty:

- **OS packages** — distro, release, package, version, fixed version, or `state` `not-fixed` /
  `wont-fix`. Arch rows with `possible: true` are "may be affected". A fix with `subscription` set
  ships only to that paid stream. Ubuntu, Alpine, and Azure Linux rows get the license line from the
  shared reference.
- **WordPress records with no CVE** — top-level `wordfence` objects, with their `url` and
  `copyright` notice.
- **Not checked** — the package, version, and `reason`. Reason `malware` means a malware advisory
  names it with a range Intel can't compare: say it may be malicious. Do not turn the others into
  findings.
- **Out of support** — the `eol` rows, with the endoflife.date link returned. Separate from vulns.
- **Other ids** — ids that are not Intel entries. List the ids returned and do not describe them
  further.

If `malicious`, `findings` and `os` are all empty, say the feed returned no matches for these
versions. Repeat that this is not a safety verdict. Still include unchecked, eol, and other rows
when they exist.

Close with the `feed` URL from the result when the tool returned one, and the Sources paragraph.

An upgrade suggestion may name only a version the tool listed. When several findings on one
package list different fixes, give each finding's fix; you may say which listed version is the
highest, but not that it fixes everything, since the feed does not say so.
