# Remediation Report: {{REPOSITORY_NAME}}

| Field | Value |
|---|---|
| Date | {{YYYY-MM-DD}} |
| Base commit | {{hash}} |
| Working branch | {{security/audit-YYYYMMDD-HHMM or "non-git: backups at security-audit/backups/<timestamp>/"}} |
| Pre-existing uncommitted changes | {{none / list of files left untouched}} |
| Policy | references/remediation-policy.md |

## 1. Summary

| Result | Count |
|---|---|
| Fixed and verified | {{n}} |
| Partially fixed | {{n}} |
| Not fixed (approval pending or no patch available) | {{n}} |
| Rolled back | {{n}} |

**Unresolved CRITICAL and HIGH findings, with the next action:**

1. {{FINDING_ID}}: {{title}}. Next action: {{action}}, owner: {{owner}}.

## 2. Changes

Repeat for each finding that was changed. Order by severity.

### {{FINDING_ID}}: {{title}}

- **Severity:** {{level}}
- **Remediation class:** {{Safe / Review / Critical}}
- **Approval:** {{not required / approved by {{user}} on {{date}}}}
- **Root cause:** {{one or two sentences}}
- **Files changed:**
  - `{{path}}`: {{summary of change}}
- **Commit:** {{hash or "not committed (non-git)"}}
- **Behavior change for users:** {{none / describe}}
- **Regression test added:** `{{test file and name}}`
- **Test failed before fix:** {{yes / no / not applicable, with reason}}

## 3. Verification

| Check | Command | Result | Notes |
|---|---|---|---|
| Vulnerability re-test | {{command or procedure}} | pass / fail | {{notes}} |
| Test suite | {{command}} | pass / fail / pre-existing failures: {{list}} | {{baseline comparison}} |
| Build | {{command}} | pass / fail | |
| Type check / lint | {{command}} | pass / fail | |
| Dependency audit | {{command}} | pass / fail | {{advisories remaining}} |
| Secret scan | {{command}} | pass / fail | masked output only |
| New outbound endpoints introduced | {{check}} | none / {{list, with approval status}} | |
| New dependencies introduced | {{check}} | none / {{list}} | |

Status per finding: `verified`, `partially verified` (reason), or `not verified` (reason).

## 4. Rollbacks

| Finding | Reason for rollback | Method (revert commit / restored backup) |
|---|---|---|
| {{FINDING_ID}} | {{reason}} | {{method}} |

If none, write "No rollbacks."

## 5. Residual risk

| Finding | Residual risk | Recommended control |
|---|---|---|
| {{FINDING_ID}} | {{risk}} | {{control}} |

## 6. Approvals pending

| Action | Class | Why approval is needed | Status |
|---|---|---|---|
| {{e.g. rotate exposed credential}} | Critical | {{reason}} | pending |

## 7. Notes on what was not done

- Git history was not rewritten.
- Credentials were not rotated or revoked unless listed as approved above.
- {{Add any further exclusions.}}
