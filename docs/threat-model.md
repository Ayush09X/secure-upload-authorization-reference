# Threat Model

## Scope

This project protects one action: uploading a file against a specific support
ticket. The assets at risk are the uploaded files and the integrity of the
ticket they are attached to.

## The roles of each value

| Value | Role |
|---|---|
| ticket ID | **identifier** — names which ticket; predictable, enumerable |
| email | **identity information** — who the user claims to be; often known or guessable |
| random token | **authorization credential** — proves the holder may upload; unguessable |

An identifier must not also function as an authorization secret: identifiers
are designed to be shared, logged, indexed, and guessed. If `ticket_id` (or
`ticket_id + email`) is all that stands between an attacker and someone
else's upload, the system has no real access control — that is the insecure
pattern this project replaces.

## Threats

### IDOR / BOLA
Insecure Direct Object Reference (Broken Object Level Authorization in OWASP
API terms): changing `t=123` to `t=124` must not grant access to another
ticket. Mitigation: tokens are bound to exactly one ticket; a mismatched
ticket ID fails authorization regardless of token validity.

### Predictable identifiers
Sequential integer ticket IDs are trivially enumerable. That is acceptable
for an *identifier* as long as authorization never depends on it.

### Authentication vs authorization
Knowing *who* someone claims to be (email) is not proof they may act on an
object. Authorization requires a separate, unforgeable credential — the
random token — checked server-side on every request.

### Token guessing
Tokens are `secrets.token_urlsafe(32)`: 256 bits of CSPRNG entropy. Brute
force is computationally infeasible, and SHA-256 hashing of stored tokens
means a database leak does not reveal usable credentials.

### Token leakage
Tokens appear exactly once, in the upload-link creation response, and are used as
bearer credentials in the upload URL. They are never logged, never stored in
plaintext, and never exposed in list endpoints. Because query-string tokens
can be exposed through browser history, server logs, analytics, or copied URLs,
real deployments should use TLS, suppress sensitive URL logging, and apply
appropriate referrer controls. This reference application sends
`Referrer-Policy: no-referrer`.

### Replay
A captured token can be replayed until it expires or is revoked. Mitigations:
optional per-token expiration (`expires_at`), immediate revocation
(`revoked_at`), and `last_used_at` auditing to detect suspicious use.

### Expiration
Time-limited tokens shrink the replay window. `expires_at` may also be NULL
for workflows that need non-expiring links — an explicit, deliberate choice.

### Revocation
Compromised tokens are revoked by setting `revoked_at`. The record is never
deleted so that abuse can be audited after the fact.

### Least privilege
A token authorizes exactly one action (`purpose = "file_upload"`) on exactly
one object (one ticket). It grants no access to ticket contents, other
tickets, or any other operation. The upload itself is further constrained:
extension allowlist, 10 MB cap, server-generated filenames, storage confined
to `uploads/`, and no execution of uploaded content.
