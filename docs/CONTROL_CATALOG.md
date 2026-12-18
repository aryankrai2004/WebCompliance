# Compliance Control Catalog — WebCompliance Scanner

Total Registered Controls: **46** (**30 HIPAA** + **16 GDPR**).  
Source definitions: `backend/app/compliance/hipaa/controls.py` and `backend/app/compliance/gdpr/controls.py`.

## 1. HIPAA Control Registry (`30` Controls)

| Control ID | Regulatory Reference | Spec Type | Automation | Category & Title |
|---|---|---|---|---|
| `HIPAA-CHK-001` | 45 CFR §164.312(e)(1) | Required | AUTOMATED | Technical Safeguards — Transmission Security: Strict HTTPS Enforcement & HSTS Header |
| `HIPAA-CHK-002` | 45 CFR §164.312(e)(1), §164.312(c)(1) | Addressable | AUTOMATED | Technical Safeguards — Transmission Security: Browser Defense-in-Depth Security Headers |
| `HIPAA-CHK-003` | 45 CFR §164.312(a)(2)(iv), §164.312(e)(1) | Addressable | AUTOMATED | Technical Safeguards — Encryption & Session Protection: Secure, HttpOnly & SameSite Cookie Flags |
| `HIPAA-CHK-004` | 45 CFR §164.312(e)(1), §164.530(c) | Required | AUTOMATED | Privacy & Transmission — PHI Exposure: PHI & Sensitive Form Submission Method |
| `HIPAA-CHK-005` | 45 CFR §164.312(a)(1), §164.312(d) | Required | SEMI_AUTOMATED | Technical Safeguards — Authentication & Access Control: Authentication Transport, Session Rotation, Logout & Isolation |
| `HIPAA-CHK-006` | 45 CFR §164.312(a)(1) | Required | AUTOMATED | Technical Safeguards — Access Control: Cache-Control on Login & Sensitive Intake Pages |
| `HIPAA-CHK-007` | 45 CFR §164.312(c)(1) | Addressable | AUTOMATED | Technical Safeguards — Integrity: Mixed Content & Third-Party Script Integrity (SRI) |
| `HIPAA-CHK-008` | 45 CFR §164.312(a)(1) | Required | SEMI_AUTOMATED | Technical Safeguards — Access Control: API Authentication Declarations & Doc Exposure |
| `HIPAA-CHK-009` | 45 CFR §164.312(b) | Required | MANUAL | Technical Safeguards — Audit Controls: Backend Audit Trail & Log Integrity |
| `HIPAA-CHK-010` | 45 CFR §164.308(b)(1), §164.314(a), §164.504(e) | Required | MANUAL | Administrative Safeguards — Business Associates: Business Associate Agreements (BAAs) |
| `HIPAA-CHK-011` | 45 CFR §164.312(e)(1) | Addressable | AUTOMATED | Technical Safeguards — Transmission Security: TLS 1.2/1.3 Protocol, Cipher Strength & Certificate Validity |
| `HIPAA-CHK-012` | 45 CFR §164.312(c)(1), §164.312(a)(1) | Required | AUTOMATED | Technical Safeguards — Integrity & Application Security: CORS, CSRF, Error Leakage & Exposed Secret Indicators |
| `HIPAA-CHK-013` | 45 CFR §164.312(a)(2)(i), §164.312(a)(2)(ii) | Required | MANUAL | Technical Safeguards — Access Control: Unique User Identification & Emergency Access Procedures |
| `HIPAA-CHK-014` | 45 CFR §164.312(a)(2)(iii), §164.312(a)(2)(iv) | Addressable | MANUAL | Technical Safeguards — Access & Encryption: Automatic Logoff & Encryption at Rest |
| `HIPAA-CHK-015` | 45 CFR §164.308(a)(1)(ii)(A)-(B) | Required | MANUAL | Administrative Safeguards — §164.308: Security Risk Analysis & Risk Management Plan |
| `HIPAA-CHK-016` | 45 CFR §164.308(a)(2), §164.308(a)(1)(ii)(C) | Required | MANUAL | Administrative Safeguards — §164.308: Assigned Security Responsibility & Sanction Policy |
| `HIPAA-CHK-017` | 45 CFR §164.308(a)(3), §164.308(a)(4) | Addressable | MANUAL | Administrative Safeguards — §164.308: Workforce Security & Information Access Management |
| `HIPAA-CHK-018` | 45 CFR §164.308(a)(5) | Addressable | MANUAL | Administrative Safeguards — §164.308: Security Awareness & Training Program |
| `HIPAA-CHK-019` | 45 CFR §164.308(a)(6), §164.308(a)(8) | Required | MANUAL | Administrative Safeguards — §164.308: Security Incident Procedures & Periodic Evaluation |
| `HIPAA-CHK-020` | 45 CFR §164.308(a)(7) | Required | MANUAL | Administrative Safeguards — §164.308: Contingency Plan, Data Backup & Disaster Recovery |
| `HIPAA-CHK-021` | 45 CFR §164.310(a)(1) | Required | MANUAL | Physical Safeguards — §164.310: Facility Access Controls |
| `HIPAA-CHK-022` | 45 CFR §164.310(b), §164.310(c) | Required | MANUAL | Physical Safeguards — §164.310: Workstation Use & Workstation Security |
| `HIPAA-CHK-023` | 45 CFR §164.310(d)(1) | Required | MANUAL | Physical Safeguards — §164.310: Device & Media Controls, Disposal & Reuse |
| `HIPAA-CHK-024` | 45 CFR §164.520 | Required | SEMI_AUTOMATED | Privacy Rule — Notice & Transparency: Notice of Privacy Practices (NPP) Availability & Content |
| `HIPAA-CHK-025` | 45 CFR §164.502(b), §164.508, §164.514(d) | Required | MANUAL | Privacy Rule — Uses, Disclosures & Minimum Necessary: Permitted Uses, Minimum Necessary & Patient Authorizations |
| `HIPAA-CHK-026` | 45 CFR §164.522, §164.524, §164.526, §164.528 | Required | MANUAL | Privacy Rule — Individual Rights: Individual Access, Amendment, Accounting & Restriction Rights |
| `HIPAA-CHK-027` | 45 CFR §164.530(a)-(d) | Required | MANUAL | Privacy Rule — Workforce Privacy: Workforce Privacy Training & Administrative Safeguards |
| `HIPAA-CHK-028` | 45 CFR §164.402, §164.414 | Required | MANUAL | Breach Notification Rule — §164.400–414: Breach Risk Assessment & Incident Documentation |
| `HIPAA-CHK-029` | 45 CFR §164.404, §164.406, §164.408, §164.410 | Required | MANUAL | Breach Notification Rule — §164.400–414: Individual, HHS & Media Notification Procedures |
| `HIPAA-CHK-030` | 45 CFR §164.316(b), §160.310 | Required | MANUAL | Enforcement & Accountability: Corrective Action Tracking & Compliance Review Sign-Off |

## 2. GDPR Control Registry (`16` Controls)

| Control ID | Article Reference | Automation | Category & Title |
|---|---|---|---|
| `GDPR-CHK-001` | GDPR Art. 12, 13, 14 | AUTOMATED | Transparency & Notices — Privacy Policy Availability & Accessibility |
| `GDPR-CHK-002` | GDPR Art. 7 & ePrivacy Art. 5(3) | SEMI_AUTOMATED | Principles & Consent — Cookie Banner, Reject/Accept Symmetry & Withdrawal |
| `GDPR-CHK-003` | GDPR Art. 7 / ePrivacy Art. 5(3) | AUTOMATED | Principles & Consent — Pre-Consent Cookies, Browser Storage & Trackers |
| `GDPR-CHK-004` | GDPR Art. 5(1)(c), Art. 25 | SEMI_AUTOMATED | Principles & Privacy by Design — Personal Data Forms, Minimization & Privacy by Default |
| `GDPR-CHK-005` | GDPR Art. 7(3), Art. 15–22 | SEMI_AUTOMATED | Data Subject Rights — Data Subject Rights & Withdrawal Disclosures |
| `GDPR-CHK-006` | GDPR Art. 5(1)(e), Art. 6, Art. 13(1)(b), Art. 13(2)(a) | SEMI_AUTOMATED | Transparency & Lawfulness — Lawful Basis, Storage Limitation & DPO Contact Disclosures |
| `GDPR-CHK-007` | GDPR Art. 28, Art. 44–49 | SEMI_AUTOMATED | International Transfers — Third-Party Processors & International Transfer Safeguards |
| `GDPR-CHK-008` | GDPR Art. 32(1)(a) | AUTOMATED | Accountability & Security — Security of Processing (Encryption in Transit) |
| `GDPR-CHK-009` | GDPR Art. 5(1)(a)-(d), Art. 6 | MANUAL | Principles & Lawful Processing — Lawfulness, Fairness, Purpose Limitation & Accuracy |
| `GDPR-CHK-010` | GDPR Art. 8, Art. 9, Art. 10 | MANUAL | Special Category & Children's Data — Health/Biometric/Genetic (Art. 9), Art. 8 & Art. 10 |
| `GDPR-CHK-011` | GDPR Art. 15, Art. 16, Art. 20 | MANUAL | Data Subject Rights — Right of Access, Data Portability & Rectification Workflows |
| `GDPR-CHK-012` | GDPR Art. 17, Art. 18, Art. 19, Art. 21, Art. 22 | MANUAL | Data Subject Rights — Erasure, Restriction, Notification, Objection & Automated Decisions |
| `GDPR-CHK-013` | GDPR Art. 24, Art. 25, Art. 26 | MANUAL | Accountability & Governance — Controller Accountability, Privacy by Design & Joint Controllers |
| `GDPR-CHK-014` | GDPR Art. 28, Art. 29, Art. 30 | MANUAL | Accountability & Governance — Processor Agreements (DPAs), Authority & RoPA |
| `GDPR-CHK-015` | GDPR Art. 5(1)(e), Art. 32, Art. 33, Art. 34 | MANUAL | Accountability & Governance — Storage Limitation, Backend Security & 72h Breach Notification |
| `GDPR-CHK-016` | GDPR Art. 35, Art. 36, Art. 37, Art. 38, Art. 39 | MANUAL | Accountability & Governance — DPIA, Prior Consultation & Data Protection Officer (DPO) |
