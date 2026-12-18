# Scanner Usage Guide — WebCompliance Scanner

1. **Assess Regulatory Applicability First:** Complete the Applicability Questionnaire (`/applicability`) to determine HIPAA/GDPR scope without guessing from domain names or IPs.
2. **Create a Scoped Project:** Define authorized domains, approved third-party hosts, included paths, excluded paths (`/logout`, `/admin`), and confirm explicit written permission (`/projects`).
3. **Run Preflight URL Validation:** Use **Validate URL** on New Website Scan (`/scan/new`) to verify HTTPS availability and DNS SSRF policy compliance before launching.
4. **Configure Optional Modules Safely:**
   - Keep active canary probing and OWASP ZAP active mode disabled unless you have explicit authorization to test those targets.
   - Upload an OpenAPI JSON/YAML spec if auditing documented API endpoints.
   - Supply synthetic test accounts only (never real patient or customer credentials); credentials remain in RAM only.
5. **Complete Manual Governance Controls:** Upload organizational policies, BAAs, DPAs, RoPAs, DPIAs, and training proof in Manual Governance (`/governance`) and record reviewer sign-offs.
6. **Generate Reports & Retest:** Export PDF, Excel (`.xlsx`), JSON, or CSV reports and schedule recurring or on-demand retests (`/schedules`).
