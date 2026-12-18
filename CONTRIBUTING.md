# Contributing to WebCompliance Scanner

Thank you for contributing to WebCompliance Scanner!

## Core Principles

1. **Privacy & Safety First:** Never commit real PHI, personal data, credentials, tokens, `.env` files, or private URLs. All test fixtures must use RFC 2606 reserved domains (`example.org`, `example.invalid`) or local ASGI mock transports.
2. **Non-Destructive Default:** New scanner capabilities must remain passive and non-destructive by default; intrusive or state-changing tests must require explicit user opt-in and scope validation.
3. **Regulatory Precision:** Never present automated observations as HIPAA or GDPR certification, never inflate pass rates by counting `MANUAL_REVIEW`/`NOT_TESTED`/`ERROR` as `PASS`, and accurately label HIPAA Required vs. Addressable specifications.

## Development Workflow

1. Fork the repository and create a feature branch from `main`.
2. Set up the local backend and frontend using `docs/development-guide.md`.
3. Add or update automated tests (`pytest` for backend, `vitest` for frontend) verifying both passing and failing cases.
4. Run all local verification checks before opening a Pull Request:
   - Backend: `ruff check app tests` and `pytest -v`
   - Frontend: `npm run test`, `npm run typecheck`, and `npm run build`
5. Fill out `.github/PULL_REQUEST_TEMPLATE.md` accurately.
