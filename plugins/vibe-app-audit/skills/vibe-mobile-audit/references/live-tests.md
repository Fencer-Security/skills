# Mobile live tests

Read after `../../shared/references/live-tests-baseline.md` (relative to this skill's directory).

Mobile live targets are different from web — there isn't a single endpoint to probe. The two
practical things to exercise:

1. **The backend API the app talks to** — probes mirror `vibe-service-audit` against the API base
   URL.
2. **The built artifact** — if the user provides an IPA or Android app archive, extract it and
   inspect the bundle for embedded secrets and config.

Dynamic / on-device probes (running the app under Frida, simulator-based cert pinning bypass,
runtime traffic interception) are out of scope — the user would need a device farm and platform
expertise. Record them as gaps if relevant.

## Setup

Inputs from the user:

- `<backend-url>` — e.g., `https://api.example.com` — for API probes.
- `<artifact>` — e.g., `/path/to/app.ipa` or the path to an Android app archive — for bundle
  inspection.

Create a fresh, empty scratch directory (`<scratch-dir>`) for extracting the artifact, and delete it
when the live tests finish, whether they succeed or not.

## Safe probes (run by default)

### S1 — Backend API: unauthenticated request

If `<backend-url>` is set: send `GET <backend-url>/<endpoint>` with no credentials and record the
HTTP status code and body.

For each known API endpoint (extract from the app's source: search for fetch / axios calls), send an
anonymous request. **Expected:** 401 / 403. **Failure verdict (Critical):** 200 with user data.

### S2 — Backend API: malformed body

Send `POST <backend-url>/<endpoint>` with header `Content-Type: application/json` and the body `{`
(a truncated JSON object). Record the status code and the first 500 bytes of the response body.

**Expected:** 400, clean. **Failure verdict (High):** 500 with stack trace.

### S3 — Backend API: signature / token spoofing

If the app uses a Bearer token, try an obviously-invalid one: send
`GET <backend-url>/<authed-endpoint>` with header `Authorization: Bearer invalid-token-12345` and
record the status code.

**Expected:** 401. **Failure verdict (Critical):** 200 (token not actually checked).

### S4 — IPA inspection (if `<artifact>` is an `.ipa`)

1. Unzip `<artifact>` into `<scratch-dir>/ipa`. The app bundle is the `<App>.app` directory under
   `<scratch-dir>/ipa/Payload/`; call it `<app-dir>` (take the first one if there are several).
2. **`Info.plist`** — it's a binary plist; convert it to XML with `plutil` (convert to `xml1`,
   writing to stdout) and read the first ~200 lines.
3. **Embedded credentials in the executable** — the executable is the file inside `<app-dir>` named
   like the bundle without `.app`. Run `strings` on it and search the output, case-insensitively,
   for `(sk_live_|sk_test_|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|xox[baprs]-)` (first 10 hits).
4. **JS bundle for React Native / Expo apps** — look in `<app-dir>` for files named `main.jsbundle`,
   `*.hbc` or `*.bundle` (first 5). For each `main.jsbundle`, run `strings` on it and search the
   output, case-insensitively, for `(secret|key|token|password)` (first 20 hits per bundle).

**Expected:** no production secrets in the bundle. **Failure verdict (Critical):** real secret
values found in the binary or JS bundle.

Also inspect:

- `Info.plist` — `NSAllowsArbitraryLoads`, declared URL schemes, usage descriptions match what the
  app actually does.
- `embedded.mobileprovision` — is this signed with a production cert? Distribution type?
- Frameworks bundled in `Frameworks/` — any unexpected ones (analytics SDKs the user didn't intend,
  fingerprinting libraries)?

### S5 — Android app archive inspection (if `<artifact>` is an Android app archive)

1. Unzip `<artifact>` into `<scratch-dir>/android`.
2. **Manifest** — `AndroidManifest.xml` in the archive is binary XML and needs `aapt2` to decode. If
   `aapt2` is available, use its `dump xmltree` subcommand on `<artifact>` with
   `--file AndroidManifest.xml` and read the first ~200 lines. If it isn't, fall back to running
   `strings` on the extracted binary `<scratch-dir>/android/AndroidManifest.xml` (first ~100 lines)
   and note that the manifest decode fell back to `strings`.
3. **Resources** — list `<scratch-dir>/android/res/xml`, if present.
4. **Native libraries** — list `<scratch-dir>/android/lib`, if present.
5. **DEX files, for embedded strings** — run `strings` on `<scratch-dir>/android/classes.dex` and
   search the output, case-insensitively, for `(sk_live_|sk_test_|AKIA[0-9A-Z]{16}|api[._]?key)`
   (first 10 hits).
6. **React Native JS bundle** — look under `<scratch-dir>/android` for files named
   `index.android.bundle` or `*.hbc` (first 5).

**Expected:** no production secrets in the DEX, no secrets in the JS bundle. **Failure verdict
(Critical):** secrets found.

If `aapt2` is missing, apply the **missing-tool protocol** with one difference: `aapt2` ships with
the Android SDK build-tools and can't easily be set up on its own — skip the manifest decode and
proceed with `strings`-based inspection. Don't offer to set up the Android SDK as part of the audit.

## Intrusive probes (consent required)

### I1 — Backend API: IDOR / authorization (with user-supplied test credentials)

If the user provides two test accounts' tokens:

- Token A requests resources `/users/<A-id>` — expect 200.
- Token A requests `/users/<B-id>` — expect 403/404.

**Consent prompt**: "Run IDOR probes against the backend with the two test tokens you provided?
Read-only. Proceed? [y/N]"

### I2 — Deep link probe (manual, requires device)

The skill can't trigger a deep link on a device, but it can:

- Construct a malicious-shaped URL based on the schemes / paths it found in the manifest.
- Print the URL and instructions: "Run `xcrun simctl openurl booted '<url>'` on iOS Simulator, or
  `adb shell am start -a android.intent.action.VIEW -d '<url>'` on Android, and report what the app
  does."

This is observational, not automated. Record as `inconclusive — user verification required` unless
the user confirms behavior.

## What to record

Same evidence shape as the baseline. For bundle-inspection findings, the "request" is the extraction
step + the file inspected; the "response" is the matched content (redact secrets — do not echo the
full secret value in the report; show prefix + length).

Cleanup: delete `<scratch-dir>` once bundle inspection is done (including after an error part-way
through). Confirm it is gone before writing the report.

In "What's next" — if the backend wasn't audited as its own target, recommend running
`vibe-service-audit` against it. The mobile audit catches client-side issues; the backend has its
own full surface to review.
