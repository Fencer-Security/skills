# Android audit reference

Read when an Android project (Kotlin / Java) or an Android sub-project of a React Native / Expo app
is detected.

## Step 1 — Map the project

Use the Glob tool:

- `AndroidManifest.xml` up to 5 directory levels deep, ignoring anything under a `build` directory
  (first 10 hits).
- `build.gradle` and `build.gradle.kts` up to 4 levels deep (first 10).
- `network_security_config.xml` up to 5 levels deep (first 5).

For React Native, the manifest is at `android/app/src/main/AndroidManifest.xml`. For pure Android
projects, it's at `app/src/main/AndroidManifest.xml`.

## Before flagging — meta-NEVER for Android

**NEVER ship a release Android build artifact with `android:debuggable="true"` in the manifest.** A
debuggable release allows `adb shell run-as <pkg>` to read the app's private storage _without root_
on any device — every shared-pref, every cached token, every SQLite file. This often appears
accidentally in vibe-coded apps when a debug manifest is merged into release. **Severity: Critical**
for release builds; check the `applicationVariants` config.

**NEVER call `addJavascriptInterface` on a `WebView` that loads anything other than packaged app
HTML** (file:// from `assets/`). Any remote URL — even one you control today — can be MITM'd or
redirected, and `addJavascriptInterface` exposes the bridged class's public methods to JS via
reflection. On API <17 this is full RCE; on API ≥17 only `@JavascriptInterface`-annotated methods
are exposed, but it's still attack surface. **Severity: Critical** for remote content.

## Step 2 — Secret storage

Modern Android: use `EncryptedSharedPreferences` (from the Jetpack Security library) or `Keystore`
directly. Plain `SharedPreferences` writes to a world-readable-within-app-UID file — fine if no one
else can read it, but old Android, rooted devices, and backup files defeat this.

Grep `*.{kt,java}` for:

- `(SharedPreferences|getDefaultSharedPreferences|getSharedPreferences)`
- `(EncryptedSharedPreferences|MasterKey|KeyGenParameterSpec)`

Severity:

- Auth token in plain `SharedPreferences`: **High**.
- API key in plain `SharedPreferences`: **Medium**.
- Sensitive data in `EncryptedSharedPreferences` with `MasterKey` properly configured: OK.
- KeyStore usage but the key is unprotected (`setUserAuthenticationRequired(false)`): OK for
  background work; flag if it's used for high-value operations (banking, payments).

## Step 3 — Network security config

API 28+ requires HTTPS by default. Cleartext exceptions go in `res/xml/network_security_config.xml`:

```xml
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="true">api.example.com</domain>
    </domain-config>
</network-security-config>
```

Read the file: `android/app/src/main/res/xml/network_security_config.xml`, if it exists.

Severity:

- `cleartextTrafficPermitted="true"` in `<base-config>` (global): **High** in production.
- Cleartext domain-config for a third-party that doesn't support TLS: **Low**, but verify the domain
  doesn't carry sensitive data.
- No `network_security_config.xml` referenced AND `usesCleartextTraffic="true"` in `<application>`:
  **High**.
- No `network_security_config.xml` AND no `usesCleartextTraffic` attribute: relies on defaults — OK
  on API 28+ (cleartext blocked by default).

## Step 4 — Manifest review

Read `AndroidManifest.xml` fully. Key things:

### `allowBackup`

```xml
<application android:allowBackup="true" ...>
```

- `true` (default on older SDKs): app data is included in cloud backup. Combined with secrets in
  `SharedPreferences`, this exposes them to anyone with the backup.
- For an app handling auth tokens / PII, set to `false` or define a `<full-backup-content>` /
  `<data-extraction-rules>` that excludes the sensitive data.

Severity: **Medium** if `allowBackup="true"` AND there's any sensitive data in app-private storage.

### Exported components

For each `<activity>`, `<service>`, `<receiver>`, `<provider>`:

- `android:exported="true"` (or implicit-true with an intent filter) means another app can invoke
  it.
- API 31+ requires `android:exported` to be set explicitly.

For each exported component, check the handler:

- Does it perform a state-changing action? Reads parameters from the Intent? **High** if it doesn't
  verify the caller's identity (`getCallingPackage()`, signature check).
- Is it a deep-link entry? Same concerns as iOS deep links — flag a handler that signs the user in
  or performs destructive actions based on intent extras. **Critical** for auth bypass.

### Permissions

Grep `android/app/src/main/AndroidManifest.xml` for `<uses-permission`, with 1 line of context after
each hit.

Flag:

- `QUERY_ALL_PACKAGES` without justification (Play Store policy concern + privacy). **Medium**.
- `SYSTEM_ALERT_WINDOW` (draw over other apps) for a non-overlay app. **Medium**.
- `WRITE_EXTERNAL_STORAGE` on API 30+ (deprecated; should use scoped storage). **Low**.
- `READ_PHONE_STATE` / `READ_PHONE_NUMBERS` for an app that doesn't need them. **Medium**.
- Any permission with no obvious code-path usage. **Low** (note as cleanup, not a vuln).

## Step 5 — Intent filters and deep links

Grep `android/app/src/main/AndroidManifest.xml` for `<intent-filter`, with 2 lines of context before
and 15 after each hit (first 50 lines of output).

For each intent filter:

- `<action android:name="android.intent.action.VIEW">` + `<data>` defines a deep link.
- Without `android:autoVerify="true"` on App Links, any app can register the same scheme/host.

Find the handler: Grep `*.{kt,java,ts,tsx,js,jsx}` for
`(getIntent\(\)|onNewIntent|Linking\.|expo-linking)` (first 20 hits).

For each handler, apply the same severity rubric as iOS URL handlers — auth tokens in the intent
data are **Critical**, destructive actions without re-auth are **High**.

## Step 6 — WebView

Grep `*.{kt,java}` for `(WebView|addJavascriptInterface|setJavaScriptEnabled|loadUrl)`.

Flag:

- `addJavascriptInterface` exposing a class to JS, AND the WebView loads anything other than
  packaged app HTML. **Critical** — JS can call any public method of the exposed class.
- `setJavaScriptEnabled(true)` + `loadUrl` with a caller-supplied URL. **High** — XSS-equivalent.
- `setAllowFileAccessFromFileURLs(true)` / `setAllowUniversalAccessFromFileURLs(true)`. **High**
  (cross-origin file access from WebView).

## Step 7 — Signing and ProGuard / R8

Grep `android/app/build.gradle` and `android/app/build.gradle.kts` (whichever exist) for
`(signingConfig|signingConfigs|minifyEnabled|shrinkResources)`.

Flag:

- Release builds without `minifyEnabled true` (no obfuscation). **Low** (not a vuln; makes reverse
  engineering easier).
- Signing config with passwords / keystore paths checked into the repo. **Critical** if the keystore
  is the production one.

## Step 8 — Tapjacking / overlay

If the app handles sensitive actions and `filterTouchesWhenObscured` isn't set on those views, an
attacker overlay can capture taps. **Low** for most apps, **Medium** for payments / 2FA UIs.

Grep `*.{kt,java,xml}` for `filterTouchesWhenObscured`.
