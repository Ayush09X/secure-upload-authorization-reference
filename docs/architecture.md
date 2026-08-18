# Architecture

## Secure upload authorization flow

```
User requests upload link
        ↓
Application verifies ticket
        ↓
Generate cryptographically random token
        ↓
Hash token
        ↓
Store hash + ticket ID + expiration
        ↓
Return upload URL
        ↓
User opens upload URL
        ↓
Server validates ticket + token
        ↓
Authorization succeeds
        ↓
Upload accepted
```

## Components

| Component | Responsibility |
|---|---|
| `app/security/token_service.py` | Generate (`secrets.token_urlsafe(32)`), hash (SHA-256), store, verify, and revoke upload tokens. Only the hash is persisted. |
| `app/security/authorization.py` | `authorize_upload(ticket_id, token)` — the single gate every upload path must pass. Fails closed with a generic error. |
| `app/security/file_validation.py` | Extension allowlist, 10 MB size cap, random server-side filenames, path traversal prevention. |
| `app/routes/tickets.py` | Ticket creation, upload-link creation, token revocation. |
| `app/routes/uploads.py` | Secure upload page (`GET /upload`) and secure file storage (`POST /upload`). |
| `app/routes/vulnerable_demo.py` | Intentionally insecure local demo of the old pattern (fake data only). |

## Authorization decision

`authorize_upload` grants access only when **all** of the following hold:

1. The ticket exists.
2. The token exists.
3. The token belongs to that ticket.
4. The token's purpose is `file_upload`.
5. The token is not revoked.
6. The token is not expired.
7. The presented token hashes to the stored hash.

Every failure returns the same generic denial, so responses do not reveal
whether a ticket or a token exists.

## Why changing the ticket ID invalidates authorization

Each token record is bound to exactly one `ticket_id` at creation time, and
verification requires both the token hash match **and** a ticket ID match.
Changing the `t=` parameter in the URL therefore fails check 3 — the token
simply does not belong to the modified ticket. This binding is what turns the
ticket ID back into a plain identifier: knowing or guessing it (or the
associated email) grants nothing without the unguessable token.

## Optional HMAC variant

`app/security/hmac_token.py` provides a stateless alternative where the token
payload (ticket ID, purpose, expiration) is signed with a server-side HMAC
secret. It removes the token table but complicates revocation and key
rotation. It is **not** the default; the random stored-token design above
remains the recommended implementation.
