# Secure Upload Authorization Reference

A self-contained reference implementation demonstrating how a
ticketing/support application can securely authorize access to
ticket-specific file uploads — replacing predictable identifiers with random
opaque tokens.

## Problem

The insecure pattern:

```
/upload?t=<ticket_id>&e=<email>
```

A ticket ID is an **identifier** and an email address is **identity
information**. Neither is a secret. Treating them as authorization means
anyone who can guess or enumerate them can access other people's uploads
(IDOR/BOLA).

## Solution

The recommended pattern:

```
/upload?t=<ticket_id>&token=<random_opaque_token>
```

The token is generated server-side with `secrets.token_urlsafe(32)` (256 bits
of CSPRNG entropy), associated with exactly one ticket, stored only as a
SHA-256 hash, revocable, and optionally expirable. The plaintext token is
returned exactly once, in the upload-link creation response, and is never
stored or logged.

## Why this is low-cost

The ticketing system, ticket IDs, and existing upload workflow all remain in
place. Only the authorization check changes: add one token table, generate a
token when building the upload link, and verify it server-side before
accepting an upload. See [docs/low-cost-remediation.md](docs/low-cost-remediation.md).

## Architecture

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

More detail: [docs/architecture.md](docs/architecture.md) ·
[docs/threat-model.md](docs/threat-model.md)

## Scope

This repository is intentionally limited to a local reference implementation.
It does not scan, probe, or integrate with external services.

## Security notes

Upload links contain bearer tokens in the URL for demonstration purposes.
Production deployments should consider URL logging, browser history, referrer
policy, link lifetime, and exchanging the bearer token for an authenticated
session where appropriate.

The upload validator enforces a 10 MiB application-level limit using bounded
streaming reads. Production deployments should also configure an appropriate
reverse-proxy/request-body limit.

## Continuous integration

GitHub Actions runs the complete Pytest suite on pushes and pull requests.

## Installation

```bash
git clone https://github.com/<your-username>/secure-upload-authorization-reference.git
cd secure-upload-authorization-reference
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit values as needed
```

## Running locally

```bash
uvicorn app.main:app --reload
# or explicitly:
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The SQLite database is created automatically on startup. Interactive API
docs are available at `http://127.0.0.1:8000/docs` and
`http://127.0.0.1:8000/redoc`.

## Docker

```bash
docker build -t secure-upload-reference .
docker run --rm -p 8000:8000 secure-upload-reference

# or with compose:
docker compose up --build
```

The application runs entirely locally and makes no external network calls.

## API examples (localhost only)

```bash
# Health check
curl http://127.0.0.1:8000/health

# Create a ticket
curl -X POST http://127.0.0.1:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}'

# Create an upload link (expires_in_seconds is optional)
curl -X POST http://127.0.0.1:8000/tickets/1/upload-links \
  -H "Content-Type: application/json" \
  -d '{"expires_in_seconds": 86400}'
# → {"ticket_id":1,"upload_url":"/upload?t=1&token=...","expires_at":"..."}

# Open the upload page (browser) or upload a file
Visit `http://127.0.0.1:8000/upload?t=1&token=<TOKEN>` in a browser.
curl -X POST "http://127.0.0.1:8000/upload?t=1&token=<TOKEN>" \
  -F "file=@report.pdf"

# Revoke a token
curl -X POST "http://127.0.0.1:8000/upload-links/<TOKEN>/revoke"

# Intentionally vulnerable local demo (educational only)
Visit `http://127.0.0.1:8000/demo/vulnerable-upload?t=1001&e=alice@example.test` in a browser.
```

## Testing

```bash
pytest
```

The suite covers token generation/randomness/storage, the full authorization
matrix (wrong token, cross-ticket token, missing/invalid/expired/revoked
tokens, modified ticket ID, ID-only and ID+email rejection), upload
validation (size, extension, path traversal, server-side filenames), and the
vulnerable demo — which is kept in separate test files from the secure
implementation.

## Security model

Every request to `GET /upload` and `POST /upload` passes through
`authorize_upload(ticket_id, token)`, which grants access only when the
ticket exists, the token exists, the token belongs to that ticket, the
purpose is `file_upload`, the token is neither revoked nor expired, and the
token matches the stored hash. All failures return the same generic HTTP 403.
Uploads are additionally constrained to 10 MB, an extension allowlist
(`.txt`, `.pdf`, `.png`, `.jpg`, `.jpeg`), random server-generated filenames,
and storage confined to `uploads/`. Uploaded files are never executed.

## Random token vs HMAC

| | Random stored token (default, recommended) | HMAC token (optional) |
|---|---|---|
| Storage | Hash stored in DB | Stateless — nothing stored |
| Revocation | Immediate, per-token | Requires denylist or short expiry |
| Key management | None | Secret rotation invalidates tokens |
| DB dependency | Required to verify | Not required to verify |

`app/security/hmac_token.py` implements the HMAC variant for comparison. It
is not the default: HMAC can reduce database token-storage requirements but
makes revocation and key management more complex.

## Integration

This project is a **reference implementation**: copy the token service,
authorization gate, and file validation patterns into your own backend and
adapt them to your stack. It is not a drop-in patch for any third-party
product.

## License

MIT — see [LICENSE](LICENSE).
