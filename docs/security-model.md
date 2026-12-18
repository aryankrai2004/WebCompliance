# Security & Privacy Model — WebCompliance Scanner

## 1. Strict Local-First Architecture

- All scan records, findings, compliance evaluations, evidence files, reports, and logs remain strictly local (`SQLite` under `local-data/database/`, files under `local-data/evidence/` and `local-data/reports/`).
- No telemetry, external analytics, cloud storage, or mandatory external AI APIs exist.
- Optional OWASP ZAP integration (`ZAP_ENABLED=false` by default) is restricted to explicitly configured local endpoints (`ZAP_BASE_URL`).

## 2. SSRF, Scope & Network Egress Enforcement

- **ScopeValidator (`backend/app/scanner/scope_validator.py`):** Validates scheme (`http`/`https` only), enforces approved domain lists, blocks private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), link-local/metadata (`169.254.0.0/16`), and loopback ranges by default (`allow_loopback_testing` toggleable only for authorized local test harnesses), and enforces redirect/hop domain boundaries.
- **NetworkEgressPolicy (`backend/app/privacy/network/egress_policy.py`):** Mediates outbound HTTP hops via explicit allowlist and DNS resolution checks prior to connection.

> **Important Security Notice:** Application-level egress controls cannot guarantee network-level air-gapping on their own. For strict compliance audits or untrusted scan targets, enforce host-level firewall / container egress rules at the operating system or virtualization layer.

## 3. Data Minimization, Redaction & Safe File Storage

- **Redaction (`backend/app/privacy/redaction/redactor.py`):** Strips Bearer tokens, API keys, cookies, passwords, email/SSN/card patterns, and high-entropy secrets before writing redacted evidence JSON or logs.
- **Volatile Synthetic Credentials (`backend/app/jobs/queue.py`):** Synthetic authentication credentials are held solely in volatile RAM (`_EPHEMERAL_SYNTHETIC_ACCOUNTS`), popped upon job execution, and never serialized to SQLite, JSON evidence, or PDF/Excel reports.
- **Uploaded Manual Evidence (`backend/app/services/governance_service.py`):** Validates extension allowlists, rejects path traversal (`../`), enforces byte size limits (`max_manual_evidence_bytes`), and computes SHA-256 checksums stored in `ManualEvidence`.
- **Frontend Security:** No `dangerouslySetInnerHTML`, zero external CDN font/CSS dependencies (`@fontsource` bundled locally), and volatile in-memory Bearer token handling in `apiClient.ts` (never persisted to browser storage).
