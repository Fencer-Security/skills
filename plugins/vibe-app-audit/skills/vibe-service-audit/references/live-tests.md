# Service live tests

Read after `../../shared/references/live-tests-baseline.md` (relative to this skill's directory).

Live target: webhook URL or API base URL, written `<target-url>` below. Apply the production guard.
For every probe, record the status code and keep the response body for the evidence excerpt.

## Safe probes (run by default)

### S1 — Unsigned payload

```text
POST <target-url>
Content-Type: application/json

{"test":"unsigned"}
```

**Expected:** 401 or 403, with no echoed input. **Failure verdict (Critical):** 200 OK, or 2xx with
the input echoed/acted on.

### S2 — Tampered signature

Send a payload with a clearly-wrong signature header (use a placeholder value for whatever the
platform expects: `Stripe-Signature: t=0,v1=00`, `X-Hub-Signature-256: sha256=00`, etc.):

```text
POST <target-url>
Content-Type: application/json
<platform-signature-header>: <obviously-invalid>

{"test":"tampered"}
```

**Expected:** 401 or 403. **Failure verdict (Critical):** 200 OK.

### S3 — Replay (if the user has a valid signed payload from a previous delivery)

Re-send a previously-valid signed payload (same signature, same body, original timestamp):

```text
POST <target-url>
Content-Type: application/json
<signature-header>: <valid-signature>
<timestamp-header>: <original-timestamp>

<the exact bytes of the original valid body, sent unmodified>
```

**Expected:** 401/403 (rejected on timestamp window) OR 200 with no duplicate side effect
(idempotency). **Failure verdict (High):** 200 OK with a duplicate side effect observed (charge,
email, row).

If the user can't provide a valid signed payload to replay, skip and record as "S3 inconclusive: no
valid signed payload available."

### S4 — Malformed JSON

```text
POST <target-url>
Content-Type: application/json

{
```

Read the first ~500 bytes of the response body.

**Expected:** 400 with a clean error. **Failure verdict (High):** 500 with a stack trace in the
response body.

### S5 — Verb mismatch

Hit a POST endpoint with GET, a GET endpoint with POST. For a webhook receiver, send
`GET <target-url>` with no body.

**Expected:** 405 Method Not Allowed. **Failure verdict (Medium):** 200 — handler doesn't gate on
method, may behave unexpectedly.

### S6 — Content-Type mismatch

```text
POST <target-url>
Content-Type: text/plain

not json
```

**Expected:** 4xx. **Failure verdict (Medium):** 500 with stack trace; or 2xx — handler accepts
wrong content type.

## Intrusive probes (consent required before each batch)

### I1 — Adversarial signed body

If the user has provided a valid signing secret AND consented:

- Oversized field (`"name": "<10MB of x>"`) → expected: bounded handling, not OOM.
- Deeply nested JSON (1000-level nesting) → expected: parser rejects or service handles.
- Unicode edge cases (RTL override, zero-width, normalization-sensitive strings) in user-data fields
  → expected: stored as-is or rejected cleanly, no crash.

**Consent prompt**: "Run adversarial-body probes with a valid signature? Sends large/nested/
unicode-heavy payloads to test parser limits. May trigger 500s. Proceed? [y/N]"

### I2 — Rate-limit probe

Send N (e.g., 100) signed requests in a tight loop and observe response codes. Expected: the service
rate-limits or backpressures; failures should be 429s, not 500s.

**Consent prompt**: "Run rate-limit probe? Sends 100 requests in 10 seconds. Will appear in your
logs and may trigger alerts. Proceed? [y/N]"

## What to record

Follow the evidence shape from the baseline. For each probe: request, response status + key
headers + body excerpt (≤200 chars, redact secrets/PII), verdict.

Cleanup: replay tests against an idempotent endpoint shouldn't leave state, but if the test caused a
charge / email / row-write, name it in the cleanup section of the report.
