# Low-Cost Remediation

An existing ticketing system with the insecure `ticket_id + email` upload
pattern does **not** need to be replaced. The remediation is additive: keep
the system, keep the ticket IDs, keep the upload workflow — change only how
uploads are authorized.

## Migration path

```
Existing ticket system
        ↓
Keep existing ticket IDs
        ↓
Add upload-token storage
        ↓
Generate random upload token
        ↓
Send tokenized upload URL
        ↓
Validate token server-side
        ↓
Keep existing upload functionality
```

## Minimal application areas to modify

1. **Upload-link generation** — wherever the current `?t=<id>&e=<email>` URL
   is built, instead generate a `secrets.token_urlsafe(32)` token, store its
   hash, and put the plaintext token in the URL exactly once.
2. **Upload authorization** — at the top of the existing upload handler,
   replace the ID/email check with a call equivalent to
   `authorize_upload(ticket_id, token)`. Everything after that line stays
   unchanged.
3. **Token storage** — one new table (token hash, ticket ID, purpose,
   created/expires/revoked/last-used timestamps). No changes to existing
   tables are required beyond a foreign key.
4. **Token expiration** — optional column plus one comparison at
   verification time.
5. **Token revocation** — an endpoint or admin action that sets
   `revoked_at`; the record is retained for audit.

## Cost profile

- No schema migration of existing ticket data.
- No new infrastructure: the token table lives in the existing database.
- No user-facing workflow change: users still click a link and upload a file.
- The insecure endpoint can be removed or redirected once tokenized links
  are issued.

This document describes a general remediation approach for an application's
own upload flow. It does not claim to describe the exact internal components
of any third-party product.

## Revocation authorization

The demo exposes token revocation as a simple endpoint so the lifecycle can be
tested locally. A production application should place revocation behind its
existing authenticated administrative/user-management authorization rather
than allowing an arbitrary bearer-token holder to invoke a destructive
management action.
