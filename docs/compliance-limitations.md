# Compliance Scope & Assessment Limitations

## Non-Certification Statement

WebCompliance Scanner produces technical observations and structured evidence workflows to assist compliance reviews under **HIPAA (45 CFR Part 164)** and **GDPR (Regulation (EU) 2016/679)**. It is **not** a certification body, and automated outputs do **not** constitute legal advice or formal regulatory compliance.

## Key Regulatory Boundaries

1. **HIPAA Required vs. Addressable Specifications:** Controls in `HIPAA-CHK-001` through `HIPAA-CHK-030` explicitly tag **Required** vs. **Addressable** specifications. Addressable does not mean optional—organizations must implement the specification, implement an equivalent alternative, or document why it is unreasonable/inappropriate.
2. **HIPAA & Deletion Rights:** HIPAA does not grant a blanket right to erase medical/designated record sets; it governs patient access (§164.524), amendments (§164.526), accounting of disclosures (§164.528), and retention (§164.530(j)).
3. **GDPR Data-Subject Rights Exceptions:** GDPR Articles 15–22 (including Article 17 erasure) are subject to statutory exemptions (legal obligations, public health, legal claims). DSAR tracking includes dedicated lawful-exception notes.
4. **Coverage Calculation Integrity:** `MANUAL_REVIEW`, `NOT_TESTED`, `NEEDS_REVIEW`, and `ERROR` are never counted as `PASS`. Automated and manual evidence coverage are reported separately.
5. **Remote Scan Limits:** Database encryption at rest, KMS/HSM protections, workforce training, BAA/DPA contract validity, and physical facility controls cannot be proven from public HTTP/DOM responses alone.
