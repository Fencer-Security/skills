# React Native / Expo audit reference

Read when `react-native`, `expo`, or `@react-native-*` is in `package.json`. Most vibe-coded mobile
apps in 2026 are Expo apps — they share the same JS-bundle threat model as a React webapp, with
mobile-specific surfaces on top.

Also read `ios.md` and `android.md` for the per-platform sub-projects (which Expo manages behind
`expo prebuild`).

## Step 1 — Map the JS surface

- **Config:** check which of `package.json`, `app.json`, `app.config.js`, `app.config.ts` exist at
  the repo root.
- **Entry points:** check which of `App.tsx`, `App.js`, `index.tsx`, `index.js`, `src/App.tsx`,
  `app/_layout.tsx` exist.
- **Expo Router (file-system routing):** list the contents of `app/`, if present (first 20 entries).

The JS bundle ships to the device — anything in `process.env`, `app.config.*`, or imported modules
is recoverable from the IPA or Android app archive.

## Before flagging — meta-NEVER for Expo / React Native

**NEVER put a server-side secret in an `EXPO_PUBLIC_*` env var.** The `EXPO_PUBLIC_` prefix is
Expo's signal that "this value is inlined into the JS bundle at build time." Anything in the bundle
ships to every device and is recoverable in seconds with `strings` or by opening DevTools on a debug
build. A `EXPO_PUBLIC_STRIPE_SECRET_KEY` doesn't just leak — it leaks to everyone who gets the app.
**Severity: Critical**.

**NEVER configure `expo-updates` to fetch from a URL the developer doesn't control end-to-end
without `codeSigningCertificate`.** OTA updates _replace the app's JS bundle_ without an app store
review. Without code signing, a network attacker (or whoever controls the update channel) can ship
malicious JS to every copy of the app in the field. **Severity: High** without signing; **Critical**
if the update channel is third-party or unencrypted HTTP.

## Step 2 — Secrets and config

Grep `*.{ts,tsx,js,jsx}` for:

- **Public env vars** (in Expo, anything in `process.env` at build time ends up in the bundle):
  `process.env.(EXPO_PUBLIC_|REACT_APP_)` (first 20 hits).
- **Non-public env reads** (these only work in server code, not in the app): `process.env.[A-Z_]+`
  (first 20).
- **Hardcoded URLs / keys:** `(api\.|\.supabase\.co|sk_live_|sk_test_|firebase)` (first 10).
- **expo-constants config access:** `Constants\.(expoConfig|manifest|expoGoConfig)\.` (first 10).

Flag:

- `EXPO_PUBLIC_*` env var holding a server-side secret (Stripe live key, Twilio auth token, database
  password). **Critical** — the `EXPO_PUBLIC_` prefix means "this is in the bundle"; putting secrets
  there is the headline vibe-coded mobile mistake.
- API keys in `extra` of `app.config.js` (also bundled). **Medium–Critical** depending on what they
  unlock.
- Hardcoded Supabase service-role key. **Critical**.

## Step 3 — AsyncStorage vs secure-store

Grep `*.{ts,tsx,js,jsx}` for:

- **AsyncStorage (not encrypted):** `(AsyncStorage|@react-native-async-storage)`
- **Secure alternatives:**
  `(react-native-keychain|expo-secure-store|@react-native-community/secure-store)`

For each `AsyncStorage.setItem` call, look at the key/value:

- `AsyncStorage.setItem("token", ...)` / `"authToken"` / `"refresh_token"`: **High**.
- `AsyncStorage.setItem("user_id", ...)`: **Low** (identifier, not credential).
- `AsyncStorage.setItem("preferences", ...)`: OK.

`expo-secure-store` writes to iOS Keychain / Android Keystore-backed encrypted storage — this is the
right place for tokens.

## Step 4 — WebView

Grep `*.{ts,tsx,js,jsx}` for:

- `(react-native-webview|WebView)`
- `(onMessage|injectedJavaScript|injectedJavaScriptBeforeContentLoaded|postMessage)`

Patterns to flag:

- `WebView source={{ uri: <attacker-influenceable-url> }}` AND `onMessage` handler that acts on the
  message data. **High**.
- `injectedJavaScript` containing user-supplied content. **Critical**.
- `originWhitelist={['*']}` AND a WebView that loads remote content. **High**.

## Step 5 — Deep linking

Expo provides `expo-linking`. Grep `*.{ts,tsx,js,jsx}` for
`(Linking\.(addEventListener|getInitialURL|parse)|useURL|createURL)`.

For each handler, walk the code path: what does it do with the URL parameters?

Flag:

- Handler reads an auth token / session ID from the URL and signs the user in. **Critical**.
- Handler performs destructive action without confirmation. **High**.
- Handler uses `parse(url).queryParams.userId` to set the current user. **Critical**.

Check `app.json` / `app.config.js` for the `scheme`: Grep `app.json`, `app.config.js` and
`app.config.ts` (whichever exist) for `scheme|associatedDomains|intentFilters`.

- Unique scheme is fine but not verified (any app can register the same scheme).
- Associated domains (universal links) require AASA / assetlinks files at the configured domain.

## Step 6 — Over-the-air (OTA) updates

`expo-updates` lets the app pull new JS bundles from a server without a store update.

- Grep `package.json` for `expo-updates`.
- Grep `app.json` and `app.config.js` for `updates`, with 10 lines of context after each hit.

Flag:

- OTA updates configured to load from a non-EAS, non-Expo, non-self-controlled URL. **High** —
  whoever controls that URL can ship code to the app.
- `updates.codeSigningCertificate` not configured for production. **Medium** — without code signing,
  a network attacker controlling the update channel can swap the bundle.

## Step 7 — Native modules from the JS package registry

React Native projects pull native code from the JavaScript package registry. Each package can
contain native iOS/Android code that runs at full app privilege.

Grep `package.json` for `"react-native-` (first 30 hits).

For unfamiliar `react-native-*` packages:

- Is it maintained? (last update > 2 years ago is a flag).
- Does it have many GitHub issues about security or setup problems?

This is a softer check — you're looking for obviously-sketchy packages. Don't flag every unfamiliar
package; flag ones that handle sensitive operations (auth, payments, crypto) and have weak signals.

## Step 8 — Hermes vs JSC

Hermes (Meta's JS engine, default in new RN versions) generates bytecode at build time. JSC ships
source. Hermes makes simple reverse-engineering harder but isn't a security boundary — don't claim
it as a control. Note in the report only if the user asks about app obfuscation.
