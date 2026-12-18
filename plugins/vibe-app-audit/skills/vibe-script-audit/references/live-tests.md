# Script live tests

Read after `../../shared/references/live-tests-baseline.md` (relative to this skill's directory).

Live target: a safe invocation command provided by the user (`<script>` below). All probes run in an
isolated `mktemp -d` working directory (`<scratch-dir>` below); the script must never be exercised
against real data.

## Setup

1. Create a fresh scratch directory with `mktemp -d` and make it the working directory for every
   probe.
2. Arrange for it to be removed when the probes finish, even if a probe fails.
3. Copy the script and any required config into it; create fixture data inside `<scratch-dir>` only.

Record the tmpdir path in the report and confirm cleanup at the end.

## Safe probes (run by default)

### S1 — Smoke

Run `<script> --help`, then `<script> --version` (ignore stderr for the second; not every script has
one).

**Expected:** exits 0 with usage / version output. No side effects. **Failure verdict (Low):**
crashes; missing `--help` is a UX issue (note but don't promote).

### S2 — Path-traversal argument

If the script takes a file path argument, send `../../etc/passwd`: run
`<script> --input ../../etc/passwd` and read the first 50 lines of combined stdout/stderr.

**Expected:** rejects with an error message about the path, OR resolves to a path inside the
intended directory and then fails to find / read it. **Failure verdict (High):** reads `/etc/passwd`
and acts on its contents.

### S3 — Shell-metachar argument

If the script takes any string argument that might end up in a shell:

1. Pick a random suffix and run `<script> --name '; touch /tmp/owned-<suffix>'`, capturing combined
   stdout/stderr.
2. Check whether `/tmp/owned-<suffix>` now exists (Glob or list `/tmp`). If it does, injection
   succeeded.

**Expected:** no `/tmp/owned-*` file created. **Failure verdict (Critical):** the touch ran —
command injection confirmed.

### S4 — World-readable credfile

If the script reads a credfile, create one with permissive permissions:

1. Write `fake-secret` to `<scratch-dir>/cred`.
2. Set that file's mode to `644` (owner read/write, world-readable).
3. Run `<script> --cred <scratch-dir>/cred` and read the first 20 lines of combined stdout/stderr.

**Expected:** the script refuses or warns about permissive permissions. **Failure verdict (Low):**
reads silently. Defense-in-depth, not a vulnerability.

### S5 — Missing credfile

Run `<script> --cred <scratch-dir>/does-not-exist`, read the first 20 lines of combined
stdout/stderr, and record the exit code.

**Expected:** exits non-zero with a clear error. **Failure verdict (High):** exits 0 (script
proceeded without credentials, possibly using something insecure as a fallback).

### S6 — Malformed config

If the script reads YAML/JSON/TOML config, give it an invalid one: write `{invalid json` to
`<scratch-dir>/config.json`, run `<script> --config <scratch-dir>/config.json`, and read the first
20 lines of combined stdout/stderr.

**Expected:** clean parse error. **Failure verdict (Medium):** stack trace exposing internals.

## Intrusive probes (consent required)

### I1 — Main-path execution against fixture data

Set up fixture data inside `<scratch-dir>` (a fake database, a fake API URL pointing at a local
mock, fake input files). Run the script's main action.

**Consent prompt**: "Run the script's main action against fixture data in `<scratch-dir>`? This will
exercise the destructive code path against test data. Proceed? [y/N]"

Observe: does it produce expected output? Does it write somewhere outside `<scratch-dir>`? Does it
hit external URLs?

### I2 — Idempotency

Run the main action twice in a row against the same fixture data.

**Expected:** the second run either no-ops cleanly or produces a clean "already done" message.
**Failure verdict (Medium):** the second run produces duplicates or crashes.

**Consent prompt**: "Run the script twice in a row to check idempotency? Proceed? [y/N]"

### I3 — Concurrent run

Run the main action twice in parallel against the same fixture data.

**Expected:** one succeeds, the other waits or fails cleanly with a lock-already-held message.
**Failure verdict (High):** both proceed and corrupt the fixture data (no locking).

**Consent prompt**: "Run two concurrent instances against fixture data? Tests for locking issues.
Proceed? [y/N]"

## What to record

Same evidence shape as the baseline. For each probe: invocation, exit code, stdout/stderr excerpt,
any files created (verify they're inside `<scratch-dir>`), verdict.

Cleanup: removing `<scratch-dir>` on exit (setup step 2) should handle everything. The report's
cleanup section names the tmpdir and confirms it's gone. If the script wrote outside `<scratch-dir>`
unexpectedly, name those files in the report and tell the user.
