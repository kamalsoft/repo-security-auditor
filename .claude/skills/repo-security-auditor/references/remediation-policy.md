# Remediation Policy

This policy governs every change the skill makes to a repository. It applies in `fix` and `audit-and-fix` modes. `audit` mode never changes application code.

## 1. Principles

- **Evidence before change.** A finding must be reproduced or traced to code before it is fixed. Record the evidence (file, line, input, observed behavior) in the report.
- **Minimal change.** Fix the root cause with the smallest diff that removes the vulnerability. Do not refactor unrelated code.
- **Reversible.** Every change must be revertible without data loss.
- **Verified.** A fix is not complete until a test or reproducible check shows the vulnerability is gone and existing behavior still works.
- **Documented.** Every fix produces an entry in `security-audit/remediation-report.md`.

## 2. Approval Boundaries

Classify each planned fix before applying it.

| Class | Examples | Action |
|---|---|---|
| **Safe (auto-apply)** | Escaping output, parameterizing a SQL query, removing a hard-coded test secret that is unused, pinning a vulnerable dependency to a patched minor/patch version, adding a missing security header, tightening file permissions on a secrets file | Apply, test, record |
| **Review (apply and flag)** | Changing an authentication check, altering a public API response shape, upgrading a dependency across a major version, changing CORS policy, changing TLS settings | Apply on a separate branch or change set, mark "needs human review" in the report |
| **Critical (require approval)** | Rotating or revoking credentials, deleting files or git history, changing data retention or deletion logic, modifying CI/CD pipelines or deployment config, disabling a security control, changing database schemas or migrations, any change that sends data to a new external endpoint, any change to hooks, MCP server configuration or agent permissions | Stop. Report the proposed change and wait for explicit user approval |

When unsure which class applies, use the higher class.

Never, under any mode:
- Print, log, or copy real secret values into reports. Report only the file, line, secret type, and a masked prefix/suffix (for example `AKIA************XYZ`).
- Upload repository contents to external scanners or services.
- Add a new outbound network call, telemetry SDK, or analytics endpoint as a "fix".
- Delete code the user did not ask to remove, other than the vulnerable lines themselves.

## 3. Backups and Change Isolation

Before the first modification in a session:

1. Confirm the working tree state. If the repository is a git repo, record `git status` and the current `HEAD`. If there are uncommitted user changes, do not overwrite them: work on top of them and list them in the report.
2. Create a checkpoint:
   - Git repo: create a branch `security/audit-<YYYYMMDD-HHMM>` and commit fixes there, one commit per finding (or per logical group), with messages referencing the finding ID.
   - Non-git repo: copy the affected files to `security-audit/backups/<timestamp>/` before editing.
3. Never rewrite history, force-push, or squash user commits.

## 4. Fix Procedure

For each finding, in severity order (Critical, High, Medium, Low):

1. **Reproduce or trace.** Show the path from input to sink, or the exact configuration causing exposure.
2. **Classify** using the table in section 2.
3. **Fix** the root cause. Prefer framework-native protections (parameterized queries, template auto-escaping, built-in CSRF middleware) over hand-written checks.
4. **Add a regression test** that fails before the fix and passes after it. If no test harness exists, add a minimal assert-based check and note the gap.
5. **Run the existing test suite** and linter. Record the exact command and result.
6. **Record** the finding ID, files changed, test added, and verification result.

If a fix breaks existing tests, either correct the fix or revert it. Do not edit tests to make them pass unless the test itself encoded the insecure behavior, and say so explicitly in the report.

## 5. Dependency Upgrades

- Prefer the smallest version that resolves the advisory.
- Update the lockfile with the package manager (`npm install`, `pip-compile`, `cargo update -p`, and so on). Do not hand-edit lockfiles.
- Read the changelog for breaking changes before crossing a major version. Major upgrades are "Review" class.
- If no patched version exists, record the finding as "unfixed - no patch available", note any mitigation, and do not vendor or patch third-party code without approval.

## 6. Secrets

- Removing a secret from code is a Safe fix only if it is replaced with a reference to an environment variable or secret manager and the value is confirmed not in use.
- A secret found in git history is **Critical**: the secret must be treated as compromised. The skill reports it and recommends rotation. The skill does not rewrite history.
- Rotation itself is always Critical and requires the user to perform or approve it.

## 7. Regression and Verification

A remediation is "verified" only when all of these hold:

- The specific vulnerability check passes (re-run the same reproduction or scan rule).
- The project's test suite passes, or failures are shown to be pre-existing (run the suite on the baseline commit to compare).
- The build succeeds.
- No new outbound endpoints, dependencies, or permissions were introduced unless approved.

Report the verification status for each finding as `verified`, `partially verified` (with reason), or `not verified` (with reason). Never report a fix as verified without running the check.

## 8. Rollback

- Each fix must be isolated enough to revert with a single commit revert or by restoring the backup.
- If verification fails after a fix, revert that fix before continuing to the next finding.
- Record every rollback in the remediation report with the reason.

## 9. Reporting Requirements

The remediation report must contain, per finding:

- Finding ID, severity, and category
- Evidence (file, line, trace or configuration)
- Class (Safe, Review, Critical) and approval status
- Files changed and a summary of the diff
- Test or check added, and the command run
- Verification status and any residual risk

Unresolved Critical and High findings must appear first in the summary, with the next recommended action.
