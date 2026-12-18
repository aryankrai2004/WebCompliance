# Security Policy

## Scope & Responsible Use

WebCompliance Scanner is intended exclusively for authorized compliance and security assessment of websites owned or explicitly approved by the operator. Misuse against unauthorized targets violates project intent and applicable law.

## Reporting a Vulnerability

**Do not open public GitHub issues for security vulnerabilities** (such as SSRF bypasses, authentication flaws, privilege escalation, path traversal, or secret exposure).

Please report suspected vulnerabilities privately to the repository maintainers via GitHub Private Vulnerability Reporting (**Security → Advisories → Report a vulnerability**) with:

1. A clear description of the vulnerability and affected component (`backend`, `frontend`, `worker`, or `deployment`).
2. Step-by-step reproduction instructions using safe localhost or synthetic fixtures.
3. Impact assessment and suggested remediation if available.

Maintainers aim to acknowledge reports within **72 hours** and coordinate a fix before public disclosure.

## Supported Versions

Only the latest release on the `main` branch receives security fixes.
