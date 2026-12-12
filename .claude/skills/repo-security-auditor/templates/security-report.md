# Security Report: {{REPOSITORY_NAME}}

| Field | Value |
|---|---|
| Date | {{YYYY-MM-DD}} |
| Mode | AUDIT / FIX / AUDIT AND FIX |
| Scope | {{full repository or focused area}} |
| Commit / branch audited | {{hash}} / {{branch}} |
| Tools used (name, version, advisory DB date) | {{list}} |
| Verdict | SECURE WITHIN AUDIT SCOPE / APPROVED WITH RESTRICTIONS / VULNERABLE / INCONCLUSIVE |

## 1. Executive summary

{{Three to five sentences. State the verdict and the most important risk first.}}

Answers:
- Can sensitive project information leave the environment? {{yes/no/unknown, with evidence ID}}
- Are there unauthorized outbound communication paths? {{yes/no/unknown, with evidence ID}}
- Are credentials adequately protected? {{yes/no/partially, with evidence ID}}
- Are dependencies sufficiently secure? {{yes/no/partially, with evidence ID}}
- Are AI agents and hooks appropriately restricted? {{yes/no/partially/not applicable, with evidence ID}}
- Which vulnerabilities were fixed? {{list of finding IDs}}
- Which vulnerabilities remain? {{list of finding IDs}}
- What additional controls are necessary? {{list}}

## 2. Findings summary

| Severity | Count | Fixed | Partially fixed | Open |
|---|---|---|---|---|
| CRITICAL | {{n}} | {{n}} | {{n}} | {{n}} |
| HIGH | {{n}} | {{n}} | {{n}} | {{n}} |
| MEDIUM | {{n}} | {{n}} | {{n}} | {{n}} |
| LOW | {{n}} | {{n}} | {{n}} | {{n}} |
| INFO | {{n}} | {{n}} | {{n}} | {{n}} |

## 3. Findings

Repeat this block for each finding, ordered by severity (CRITICAL first).

### {{FINDING_ID}}: {{short title}}

- **Category:** {{OWASP / secrets / exfiltration / dependency / agent / infrastructure / config}}
- **Severity:** {{CRITICAL / HIGH / MEDIUM / LOW / INFO}}
- **Confidence:** {{confirmed / likely / possible}}
- **Location:** `{{path}}:{{line}}` or `{{config location}}`
- **Affected component:** {{name}}
- **Explanation:** {{root cause in plain terms}}
- **Potential impact:** {{what an attacker or leak could do}}
- **Evidence:** {{trace, command output or test result; secrets masked}}
- **Reproduction method:** {{steps}}
- **Recommended fix:** {{minimal change}}
- **Verification method:** {{check or test that proves the fix}}
- **Remediation class:** {{Safe / Review / Critical}}
- **Status:** {{open / partially fixed / fixed-verified / not fixed: reason}}

## 4. Checks not performed

| Area | Reason not checked | Residual risk |
|---|---|---|
| {{area}} | {{reason}} | {{risk}} |

## 5. Verdict rationale

{{Explain the verdict against the evidence above. Do not claim completeness for anything listed in section 4.}}

## 6. Required approvals

| Action | Reason | Approver | Status |
|---|---|---|---|
| {{e.g. rotate exposed key}} | {{reason}} | {{user}} | pending |

## 7. Generated reports

- security-audit/EXECUTIVE_SUMMARY.md
- security-audit/REPOSITORY_INVENTORY.md
- security-audit/SECURITY_FINDINGS.md
- security-audit/DATA_EXFILTRATION_REPORT.md
- security-audit/NETWORK_ENDPOINTS.md
- security-audit/SECRETS_AND_CREDENTIALS.md
- security-audit/DEPENDENCY_AUDIT.md
- security-audit/AI_AGENT_SECURITY.md
- security-audit/INFRASTRUCTURE_SECURITY.md
- security-audit/REMEDIATION_PLAN.md
- security-audit/REMEDIATION_REPORT.md
- security-audit/VERIFICATION_RESULTS.md
- security-audit/SECURITY_FINDINGS.json
