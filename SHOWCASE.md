# Repo Security Auditor

Read-only security audits for repositories and third-party code, with a decision and a verdict before you adopt it. The skill reads the code without running it, reports each finding with a file, a line and evidence, and says what it could not check.

Author: Kamalesh · License: MIT · Version 0.1.1

## Skills

Ask which mode fits your situation. Each mode is a flow in the same skill.

- **Audit a repository.** Full read-only audit of a repository or a third-party skill, MCP server or tool. Use when the user wants a security review, asks "is this safe to use", or wants to check code before adopting it.
- **Trace data leaving the code.** Follows data from files, environment variables and logs to outbound network calls, and flags credentials or personal data sent to undocumented hosts. Use when the user asks where data goes, or suspects exfiltration or telemetry.
- **Audit dependencies.** Checks package manifests and lockfiles for known vulnerabilities, unpinned versions and install-time scripts. Use when the user asks about supply-chain risk, outdated packages or a `postinstall` script.
- **Review agent configuration.** Checks skills, hooks, MCP servers and permissions in AI-agent setups, including prompt-injection text. Use when the user adds an agent skill, hook or MCP server, or asks what an assistant is allowed to do.
- **Review large repositories in chunks.** Splits a large repository into bounded chunks, reviews each one, and reports exactly which files were covered. Use when a single review would skip files, or the repository is too big for one pass.
- **Fix issues in your own code.** Finds and fixes vulnerabilities with minimal, tested changes, each classed Safe, Review or Critical. Use only on code you own, in a copy you control. Use when the user asks to fix security problems.
- **Install into a project.** Installs the skill for the AI agents already used in a project, and removes it again on request. Use when the user wants the auditor available in a repository or in every project.

## Decisions and verdicts

Every audit ends in a verdict, and the summary turns findings into one decision.

- **REJECT.** A critical finding, or a high-severity finding where data may leave the machine. Do not use it.
- **REVIEW BEFORE USE.** High-severity findings, an inconclusive audit, or areas that were not checked. Do not use it until a person has reviewed the issues.
- **USE WITH CONTROLS.** Only medium-severity findings. Use it after the listed controls are in place.
- **USE.** Nothing significant in the checked areas. Re-audit when it updates.

Verdicts: **VULNERABLE**, **INCONCLUSIVE**, **APPROVED WITH RESTRICTIONS**, **SECURE WITHIN AUDIT SCOPE**. A verdict describes the audit. A decision says what to do with the item.

## Safety and access

- Reads code only. Never runs, installs or builds the code it audits.
- Masks secret values. Reports show the file, the line and a masked prefix.
- Reviewers can use `Read`, `Grep` and `Glob`. Only report writing is directed to a report folder.
- Fix mode and dependency checks are for code you own, in a copy you control.
- Code is sent to the model provider during an audit. Do not audit code you cannot send there.

## Install

```bash
claude plugin marketplace add kamalsoft/repo-security-auditor
claude plugin install repo-security-auditor@repo-security-auditor-marketplace
```

Or, in Claude Code: `/plugin marketplace add kamalsoft/repo-security-auditor`, then `/plugin install repo-security-auditor@repo-security-auditor-marketplace`.

## Details

Source: github.com/kamalsoft/repo-security-auditor
Categories: security, audit, supply-chain
Tags: security, audit, supply-chain, exfiltration, dependencies, code-review, ai-agents, mcp
Version: 0.1.1
Status: the skill and installer are tested with simulated model output. A full run on a real repository is not yet complete.
