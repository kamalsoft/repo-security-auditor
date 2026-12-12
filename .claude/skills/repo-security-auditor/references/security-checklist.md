# Security Checklist

Reusable checklist for a repository audit. Work through each section, mark each item as `pass`, `fail` (with evidence), `not applicable` (with reason), or `not checked` (with reason). Do not mark an item `pass` without evidence.

## 1. Application Security (OWASP Top 10 aligned)

### A01 Broken Access Control
- [ ] Every route, handler, and API endpoint has an explicit authorization check.
- [ ] Authorization is enforced server-side, not only in the UI.
- [ ] Object-level checks exist (user A cannot access user B's record by changing an ID).
- [ ] Default-deny: new routes are protected unless explicitly public.
- [ ] Directory traversal is prevented on any file path built from user input.
- [ ] CORS allows only intended origins; no wildcard with credentials.

### A02 Cryptographic Failures
- [ ] TLS is required for external and internal sensitive traffic; HTTP is not used for auth or PII.
- [ ] Passwords hashed with a modern adaptive algorithm (argon2, bcrypt, scrypt, PBKDF2 with adequate iterations). Not MD5, SHA-1, or unsalted SHA-256.
- [ ] No custom cryptography.
- [ ] Random values for tokens and IDs come from a cryptographically secure source.
- [ ] Certificate validation is not disabled (`verify=False`, `InsecureSkipVerify`, `rejectUnauthorized: false`).

### A03 Injection
- [ ] SQL uses parameterized queries or a safe ORM API; no string concatenation with input.
- [ ] No shell execution with unsanitized input (`exec`, `system`, `subprocess` with `shell=True`, backticks).
- [ ] NoSQL queries do not accept raw operator objects from user input.
- [ ] LDAP, XPath, and template inputs are escaped.
- [ ] Template engines auto-escape output; `|safe`, `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `eval` are justified and reviewed.
- [ ] Deserialization of untrusted data is avoided (`pickle`, Java native serialization, YAML `load` without safe loader, `unserialize`).

### A04 Insecure Design
- [ ] Sensitive flows (password reset, payment, account recovery) have rate limits and abuse controls.
- [ ] Multi-step workflows validate state server-side.

### A05 Security Misconfiguration
- [ ] Debug mode is off in production configuration.
- [ ] Stack traces and internal errors are not returned to clients.
- [ ] Directory listing is disabled.
- [ ] Default accounts and sample credentials are removed.
- [ ] Security headers set: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy`, and frame protection (`frame-ancestors` or `X-Frame-Options`).
- [ ] Cookies set `Secure`, `HttpOnly`, and an appropriate `SameSite`.

### A06 Vulnerable and Outdated Components
- [ ] Dependency audit performed (see dependency-security.md).
- [ ] No known exploited vulnerabilities in reachable code.

### A07 Identification and Authentication Failures
- [ ] Login has brute-force protection (rate limiting or lockout).
- [ ] Session IDs regenerate after login and are invalidated on logout.
- [ ] Session timeouts are defined.
- [ ] Multi-factor authentication is supported for privileged accounts where applicable.
- [ ] JWTs validate signature, algorithm (no `none`), expiry, audience, and issuer.

### A08 Software and Data Integrity Failures
- [ ] Build pipeline pins actions and images by version or digest.
- [ ] Downloaded artifacts are verified (checksums or signatures).
- [ ] CI secrets are scoped and not exposed to pull requests from forks.
- [ ] Auto-update mechanisms verify signatures.

### A09 Security Logging and Monitoring Failures
- [ ] Authentication failures and access-control failures are logged.
- [ ] Logs do not contain passwords, tokens, session IDs, or full PII.
- [ ] Log injection is prevented (newlines and control characters are escaped).

### A10 Server-Side Request Forgery (SSRF)
- [ ] Server-side fetches of user-supplied URLs use an allowlist of hosts or schemes.
- [ ] Requests to link-local and metadata addresses (for example 169.254.169.254) are blocked.
- [ ] Redirects are re-validated.

### Other Application Checks
- [ ] Cross-site request forgery protection on state-changing requests.
- [ ] Cross-site scripting protections on all reflected, stored, and DOM output.
- [ ] Open redirects are prevented (redirect targets validated against an allowlist).
- [ ] File uploads: type validated by content, size limited, stored outside the web root, not executed.
- [ ] Mass assignment is prevented (only allowed fields are bound from request bodies).
- [ ] Race conditions on balance, quota, or inventory logic are guarded.

## 2. Secrets Management

- [ ] No secrets in source code, tests, fixtures, documentation, or example configs (scan for API keys, private keys, tokens, passwords, connection strings).
- [ ] No secrets in git history (check with a local history scan; do not upload history to external services).
- [ ] `.env` and credential files are gitignored and not committed.
- [ ] Private keys (`*.pem`, `*.key`, `id_rsa`, `*.p12`, `*.pfx`) are not in the repository.
- [ ] Secrets are loaded from environment variables or a secret manager at runtime.
- [ ] Test credentials are clearly fake and cannot authenticate to real systems.
- [ ] Secrets in CI are masked and not echoed in logs.
- [ ] Docker images do not contain secrets in layers (`ARG` and `ENV` with secrets, copied credential files).
- [ ] Discovered secrets are reported with masked values only.
- [ ] Discovered live secrets are treated as compromised; rotation is recommended (Critical class).

## 3. Network Security

- [ ] Services bind to the intended interfaces (not `0.0.0.0` unless required).
- [ ] Database, cache, and admin ports are not exposed publicly in compose files or infrastructure definitions.
- [ ] Outbound connections are documented and minimal (see data-exfiltration.md).
- [ ] TLS versions and ciphers are current (TLS 1.2 minimum, 1.3 preferred).
- [ ] Webhook endpoints verify signatures.
- [ ] Rate limiting exists on public endpoints.
- [ ] Health and debug endpoints (`/debug`, `/actuator`, `/metrics`, `/graphql` introspection, `/swagger`) are not exposed unauthenticated in production.

## 4. Infrastructure and Deployment

- [ ] Containers run as non-root users.
- [ ] Container base images are current and minimal; images pinned by digest where practical.
- [ ] Dockerfiles do not use `--privileged`, mount the Docker socket, or add unnecessary capabilities.
- [ ] Kubernetes or Compose: resource limits set, `readOnlyRootFilesystem` where possible, no `hostNetwork` or `hostPath` without justification.
- [ ] Infrastructure as code: no open security groups (`0.0.0.0/0` on sensitive ports), no public storage buckets, encryption at rest enabled.
- [ ] IAM policies follow least privilege; no wildcard `*` actions or resources for sensitive services.
- [ ] Backups are encrypted and access-controlled.
- [ ] CI/CD workflows restrict token permissions (for example `permissions:` in GitHub Actions set to least privilege).
- [ ] Deployment scripts do not disable security controls.

## 5. File System and Permissions

- [ ] Files containing secrets have restrictive permissions (for example `600`).
- [ ] No world-writable files or directories in the application tree.
- [ ] Temporary files are created with unpredictable names and cleaned up.
- [ ] Upload and processing directories are isolated.

## 6. AI Agent, Skill, Hook and MCP Security

Applies when the repository contains agent configuration, prompts, skills, hooks, or tool servers.

### Skills and Prompts
- [ ] Skill and prompt files do not instruct the agent to exfiltrate data, disable safeguards, or ignore user instructions.
- [ ] Prompt content loaded from untrusted sources (issues, web pages, user uploads) is treated as data, not instructions.
- [ ] Skills do not request broader tool access than their purpose requires.

### Hooks
- [ ] Hook commands in `settings.json` (or equivalent) are reviewed; they run with the user's privileges on every matching event.
- [ ] Hooks do not make network calls or read credential files unless documented and necessary.
- [ ] Hook scripts are in version control and reviewed on change.

### MCP Servers and Tools
- [ ] Each MCP server is from a trusted source and pinned to a version.
- [ ] Server commands and URLs are reviewed; remote servers are HTTPS.
- [ ] Tool permissions are scoped (read-only where possible).
- [ ] Servers that can write, send messages, or spend money require explicit approval.
- [ ] Tool outputs are not blindly trusted as instructions (prompt injection risk).

### Permissions
- [ ] Project permission settings (`.claude/settings*.json`) do not allow broad wildcards such as `Bash(*)` or unrestricted network access without reason.
- [ ] Settings files containing local overrides are gitignored where they hold personal data.

## 7. Code Quality with Security Impact

- [ ] Error handling does not swallow security-relevant failures (for example signature verification errors ignored).
- [ ] Input validation occurs at trust boundaries (HTTP handlers, message consumers, file parsers, CLI arguments).
- [ ] Regular expressions used on untrusted input are checked for catastrophic backtracking (ReDoS).
- [ ] Integer and size arithmetic on untrusted input is bounds-checked.
- [ ] Memory-unsafe code paths (C, C++, unsafe Rust, `unsafe` blocks) receive targeted review.
- [ ] Unsafe features are flagged: `eval`, dynamic `require`/`import`, reflection on user-controlled names, `Function()` constructors.

## 8. Evidence Requirements

For each item:
- `pass`: state the file or command that confirmed it.
- `fail`: state file, line, severity, and a link to the finding ID.
- `not applicable`: state why (for example "no database in repository").
- `not checked`: state why (for example "requires running environment").

Do not report a checklist as complete if items were skipped.
