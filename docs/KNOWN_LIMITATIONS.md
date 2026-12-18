# Known Limitations & Legal Disclaimers — WebCompliance Scanner

## 1. Non-Certification Notice

**WebCompliance Scanner is a technical and evidence-management assessment tool, not a legal or regulatory certification authority.** Automated scan results cannot by themselves establish compliance with HIPAA (45 CFR Part 160 & 164) or GDPR (Regulation (EU) 2016/679). All legal applicability determinations, policy reviews, and remediation sign-offs require qualified privacy, security, and legal personnel.

## 2. Boundary of Website-Only Inspection

- **Internal Backend Infrastructure:** A remote HTTP/browser scan cannot directly verify database encryption at rest, key management hardware (KMS/HSM), server OS hardening, internal workforce access reviews, physical facility locks, or executed Business Associate Agreements / Data Processing Agreements. Those controls are represented in the registry as `MANUAL` or `SEMI_AUTOMATED` and rely on uploaded manual evidence + reviewer approval.
- **GDPR Jurisdiction & Cross-Border Transfers:** Detecting an external third-party script domain indicates external resource loading, not automatically an unlawful Chapter V international transfer. Legal teams must record vendor establishment, adequacy decisions, or Standard Contractual Clauses (`GDPR-CHK-007`).
- **Cookie & Consent Legal Interpretation:** The Playwright consent state machine records technical storage/request transitions before and after clicking Reject/Accept buttons; classifying strictly necessary cookies remains subject to legal review under ePrivacy / member-state rules.

## 3. Operational Boundaries

- **Single-Worker Volatile State:** Volatile synthetic authentication credentials (`_EPHEMERAL_SYNTHETIC_ACCOUNTS`) and access tokens live strictly in process memory for local privacy; running multi-process Uvicorn workers is unsupported unless replaced by an encrypted IPC store.
- **Optional OWASP ZAP Integration:** Requires a separately started local ZAP daemon (`ZAP_ENABLED=true`) and explicit scan authorization for active rules.
- **Network Isolation:** Application-level `NetworkEgressPolicy` and `ScopeValidator` reduce unintentional outbound requests, but full egress containment requires host-level firewall / network namespace controls.
