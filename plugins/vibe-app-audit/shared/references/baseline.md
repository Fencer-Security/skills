# Baseline static checks

Read this from every `vibe-*-audit` skill. These four checks apply regardless of category — they
catch failures that show up in webapps, services, bots, scripts, and MCP/agent code alike.

Run them in order. Each is independent; finish one, write findings to a running list, move on.

## Missing tools — missing-tool protocol

Several checks need an external CLI (`opengrep`, PyPA's Python dependency auditor, `bundler-audit`,
`govulncheck`, etc.). When a required tool is not on `PATH`:

1. **Tell the user what's missing and what it does.** One sentence each.
2. **Link the tool's project page** from the table below, so the user can follow the project's own
   setup instructions. Prefer methods that work at user level, without root or administrator rights,
   through tooling the user already has.
3. **Ask: `<tool> is not available. Set it up (see <project page>) and then run the check? [y/N]`.**
   Default no.
4. **On yes:** once the tool has been set up (by the user, or by following the project's documented
   user-level method with the user's approval), verify the binary is now on `PATH`, then run the
   check. If setup fails, record the error in the report and continue without the check (do not
   retry or escalate privileges).
5. **On no:** skip the check and record in the report's "Gaps in this audit" section:
   `<check> skipped: <tool> not available and user declined setup`.

Never set anything up without an explicit yes. Never use elevated privileges (root, administrator,
or privilege-escalation tools). Never alter the user's shell init files — if a binary lands in a
directory not on `PATH` (e.g., `~/.local/bin`), tell the user the absolute path and what to add to
their `PATH`, then skip the check this run.

Tools this baseline may need:

| Tool                             | What it does                                                                    | Project page                                         |
| -------------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `gitleaks`                       | Purpose-built secret scanner; 100+ rules + git history                          | https://github.com/gitleaks/gitleaks                 |
| `opengrep`                       | SAST scanner (preferred); LGPL-2.1 OSS fork of semgrep, same ruleset shortcuts  | https://github.com/opengrep/opengrep                 |
| `semgrep`                        | SAST scanner; fallback if opengrep is unavailable                               | https://github.com/semgrep/semgrep                   |
| PyPA's Python dependency auditor | Audits Python dependencies against known advisories                             | https://github.com/pypa (the PyPA org lists it)      |
| `bundler-audit`                  | Audits a Ruby `Gemfile.lock` against known advisories; binary is `bundle-audit` | https://github.com/rubysec/bundler-audit             |
| `govulncheck`                    | Go vulnerability checker; needs the Go toolchain                                | https://pkg.go.dev/golang.org/x/vuln/cmd/govulncheck |
| JS package manager               | Built-in audit for Node deps; must already be present. Skip and note if not     | none — don't set one up just to audit                |

If a tool the user uses every day is missing (e.g., they have a Go project but no Go toolchain),
don't offer to set up Go — that's beyond the scope of an audit. Skip the check.

## Check A — Exposed secrets

**Before flagging a secret, ask yourself**: is this a _bundled_ secret (will reach every user of the
app) or a _committed-but-server-only_ secret (reached only by attackers with repo access)? The blast
radius is very different. A Stripe live key in `NEXT_PUBLIC_*` is **Critical** every time — it ships
to every browser. The same key in a committed dotenv file that's gitignored-but-in-history is
**High** — exposed to whoever pulls history, not to every visitor.

**Run gitleaks** — it's purpose-built for this and dramatically better than hand-rolled grep because
it (a) handles git history, not just the working tree, (b) ships with 100+ validated rules for known
secret formats, (c) has an entropy heuristic for unknown secrets, and (d) knows how to redact in
output.

If `gitleaks` is on `PATH`, run its `detect` mode twice from the repo root, both times with
`--source .`, `--no-banner`, `--redact` and `-v`:

1. **Working tree + uncommitted** (matches files in the audit scope): add `--report-format json`.
2. **Git history** (catches "we removed it but it's still in the log"): add `--log-opts="--all"`.

If `gitleaks` isn't available, apply the **missing-tool protocol**: ask the user whether they want
to set up gitleaks (https://github.com/gitleaks/gitleaks) and then run secret detection, default no.
On no, fall back to the minimal grep set below — but record in the report that secret scanning was
done with grep, not gitleaks, and is best-effort.

### Fallback grep (only if gitleaks declined / unavailable)

1. **Public env vars holding non-public-looking values** — the dangerous pattern in vibe-coded apps.
   Grep for
   `(NEXT_PUBLIC_|VITE_|REACT_APP_|EXPO_PUBLIC_|PUBLIC_)[A-Z_]*(SECRET|KEY|TOKEN|PASSWORD|SERVICE_ROLE)`
   in `*.ts`, `*.tsx`, `*.js`, `*.jsx` files and in dotenv files (files whose name starts with a dot
   followed by `env`: the base file and its `.local` / `.production` / other variants).
2. **Supabase service role key** — the headline incident. Grep for `service_role|SERVICE_ROLE_KEY`
   in `*.ts`, `*.tsx`, `*.js`, `*.jsx`, `*.py` files.
3. **Dotenv file committed or in history** (catches the case gitleaks would also catch). With git,
   list the tracked files and look for a dotenv file at the repo root — the base file, or the base
   name followed by a dot and a suffix (`.local`, `.production`, …). No match means no dotenv file
   is tracked. Then read the git log across all refs with full history, limited to the base dotenv
   file and its `.local` and `.production` variants; the first 20 lines are enough. Any commit
   listed means the file was in history.

The fallback grep is intentionally minimal — it catches the two highest-signal vibe-coded mistakes
(`*_PUBLIC_*_SECRET` and Supabase service role) without competing with gitleaks on broader coverage.
If the user declined gitleaks, the report says so.

**Severity guide** (applies to either source — gitleaks finding or grep hit):

- Production API key (Stripe live, AWS, etc.) committed to repo or in history: **Critical**.
- Service role key in any client-bundled file (`NEXT_PUBLIC_*`, imported into a client component,
  anything in `pages/`/`app/` that isn't `'use server'` / API route): **Critical**.
- Bot token, OAuth client secret, or signing secret in a committed file: **Critical**.
- Test keys committed: **Medium** (still bad practice, lower blast radius).
- Dotenv file in git history but currently gitignored: **High** — secrets need rotation, gitignore
  alone doesn't help.

A `NEXT_PUBLIC_SUPABASE_ANON_KEY` is _expected_ and not a finding by itself — the anon key is meant
to be public. The finding is when the _service role_ key has been exposed, or when RLS isn't enabled
to make the anon key safe to expose (that's a category-specific check).

When reporting gitleaks output: don't dump the JSON. Group by rule (e.g., "Stripe live key, 3
findings") and list file:line for each.

## Check B — Static analysis (SAST)

Run a SAST scan if a scanner is available. Prefer [`opengrep`](https://github.com/opengrep/opengrep)
(LGPL-2.1, the OSS fork of semgrep maintained by ex-Semgrep contributors); fall back to `semgrep` CE
if opengrep isn't available. Both accept the same ruleset shorthands. Lead with the security-focused
rulesets — `--config=auto` includes a lot of code-quality rules that aren't security findings and
dilute the report.

Pick the scanner: `opengrep` if it's on `PATH`, else `semgrep` if it's on `PATH`, else none. Run the
chosen scanner against the repo root (`.`) with
`--config=p/security-audit --config=p/owasp-top-ten --json --quiet`. If those rulesets fail to fetch
(offline, etc.), fall back to `--config=auto --json --quiet` and read only the first 200 lines of
output.

If neither `opengrep` nor `semgrep` is available, apply the **missing-tool protocol**: ask the user
whether they want to set up opengrep (https://github.com/opengrep/opengrep) and then run static
analysis, default no. On yes, re-run the scan once it's available. On no, record in the report's
"Gaps in this audit" section and continue. Don't try to recreate a SAST scanner with grep.

If results are returned, group findings by rule and severity. Don't dump raw scanner JSON into the
report — pick the highest-severity 5–10 findings and summarize them.

## Check C — Dependency audit

Detect the lockfile and pick one tool per ecosystem — running the default Node registry client's
audit against another package manager's lockfile produces noise:

| Ecosystem | Signal at the repo root                    | Audit to run                                                                |
| --------- | ------------------------------------------ | --------------------------------------------------------------------------- |
| Node      | A JavaScript lockfile (see below)          | The built-in audit of the package manager that wrote it, JSON output        |
| Python    | `requirements.txt`                         | PyPA's Python dependency auditor on that file (`-r requirements.txt`), JSON |
| Python    | `pyproject.toml` and no `requirements.txt` | PyPA's Python dependency auditor on the project, JSON                       |
| Ruby      | `Gemfile.lock`                             | `bundler-audit`'s `check --update` (refreshes the advisory database first)  |
| Go        | `go.mod`                                   | `govulncheck ./...`                                                         |

For Node, the lockfile picks the tool. Each JavaScript lockfile is named after the package manager
that wrote it (`package-lock.json` for the default registry client, a `*.lock` or `*-lock.yaml` file
named after the others). Run only that manager's audit; where a manager nests its audit under a
registry subcommand, use that form.

If more than one JavaScript lockfile is present, prefer the non-`package-lock.json` one (the project
has moved to that manager) and note the extra lockfile in the report.

Report counts by severity from the audit tool's own classification. Highlight any **Critical** or
**High** with a known exploit (audit tools usually note this). Don't list every Low — just count
them.

If the detected-stack audit tool is missing (e.g., PyPA's Python dependency auditor,
`bundler-audit`, `govulncheck`), apply the **missing-tool protocol** — tell the user, link the
project page from the table above, run the check once it's set up on yes, skip and record on no.

For Node projects, the package manager is whatever the project already uses; if it's missing on the
user's machine, skip and note — don't offer to set up a JS package manager just to run an audit.

## Check D — Monitoring and logging

Mostly observational — most vibe-coded apps have nothing here, and "nothing here" is itself the
finding.

1. **Logging libraries.** Grep `package.json` for `"(winston|pino|bunyan|sentry|datadog|loglevel)"`,
   and `requirements.txt` / `pyproject.toml` for `(sentry-sdk|loguru|structlog)`. A manifest that
   doesn't exist is expected; ignore it rather than reporting it.
2. **Error tracking.** Grep for `Sentry\.(init|captureException)` in `*.ts`, `*.js`, `*.py` files;
   the first 5 hits are enough.
3. **Auth event logging.** Grep for `log.*(login|signin|signup|auth|failed)` in `*.ts`, `*.js`,
   `*.py` files; the first 10 hits are enough.

**Severity guide:**

- No error tracking _and_ the app handles user data: **Medium** — you won't find out about breaches
  until users complain.
- No logging of authentication events (logins, failures, password changes): **Medium**.
- Logging exists but logs raw request bodies / tokens / passwords: **High** — logs become a
  secondary leak vector.
- Console-only logging in production: **Low** (but worth flagging).

This check is necessarily heuristic — absence of monitoring code doesn't mean absence of monitoring
(could be at the platform layer, e.g., Vercel logs). Note this caveat in the report.
