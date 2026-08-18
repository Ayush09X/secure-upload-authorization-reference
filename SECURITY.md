# Security Policy

## Purpose

This project is for **defensive security engineering**. It demonstrates how
to replace an insecure upload-authorization pattern (`ticket_id + email`)
with random opaque, hashed, revocable upload tokens.

## Intentionally vulnerable endpoint

`GET /demo/vulnerable-upload` is intentionally insecure **by design**, to
demonstrate the anti-pattern. It:

- runs only against fake, hard-coded local tickets and email addresses;
- is clearly labeled "EDUCATIONAL VULNERABLE DEMONSTRATION — LOCAL ONLY";
- must never be exposed to a network or pointed at real data;
- must not be tested against any system without explicit authorization.

## Boundaries

- The project does not contact external systems.
- No PaperCut infrastructure is included or required.
- No scanners, enumeration tools, or exploit automation are included.
- No real credentials, tokens, or user data are included. All secrets are
  read from environment variables (see `.env.example`).

## Reporting issues

If you find a security issue in the *secure* implementation (token service,
authorization, file handling), please open a private report with the
repository maintainer rather than a public issue.
