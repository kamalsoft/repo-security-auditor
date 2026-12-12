# repo-security-auditor

An AI skill that audits software repositories for security problems. It reads the code, reports each finding with a file, a line and evidence, and gives a verdict on the audit. It is meant for checking third-party code before you adopt it: a repository, a skill, an MCP server, or a tool.

The skill never runs the code it audits.

**Author:** Kamalesh · **License:** MIT (see [LICENSE](LICENSE))

**Status:** the skill, its recursive review scripts, the installer, and the generated instructions for other agents are in the repository. They have been tested with simulated model output. A real end-to-end model run has not been completed.

## Contents

1. [Repository status](#repository-status)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [The skill](#the-skill)
5. [Installer and other agents](#installer-and-other-agents)
6. [Reports](#reports)
7. [Decision rules](#decision-rules)
8. [Verdicts](#verdicts)
9. [Recursive review for large repositories](#recursive-review-for-large-repositories)
10. [Safety model](#safety-model)
11. [Limitations](#limitations)
12. [Repository layout](#repository-layout)

---

## Repository status

In the repository now:

| Part | Path |
|---|---|
| Skill | `.claude/skills/repo-security-auditor/SKILL.md` |
| Method references | `.claude/skills/repo-security-auditor/references/` |
| Report templates | `.claude/skills/repo-security-auditor/templates/` |
| Recursive review scripts and protocol | `.claude/skills/repo-security-auditor/rlm/` |
| Installer | `.claude/skills/repo-security-auditor/install.py` |
| Generated instructions for other agents | `agents/` |

The scanning tools that were once part of this repository are not included. The skill does not depend on them.

---

## Requirements

| Requirement | Used for | Check |
|---|---|---|
| Git 2.x | Repository history | `git --version` |
| Python 3.9 or newer (standard library only) | Installer and recursive review scripts | `python3 --version` |
| Claude Code CLI | Running the skill | `claude --version` (tested with 2.1.332) |
| Claude account, signed in to Claude Code | The model reads the code | `claude -p "reply OK"` |

---

## Installation

### 1. Get the repository

```bash
git clone <this-repo-url> ~/code/repo-security-auditor
cd ~/code/repo-security-auditor
```

### 2. Install Claude Code and sign in

```bash
claude                  # signs in on first use
claude -p "reply OK"
```

### 3. Make the skill available

**Project scope** (this repository only): open Claude Code in the repository. The skill loads from `.claude/skills/`.

**User scope** (every project on your machine):

```bash
python3 .claude/skills/repo-security-auditor/install.py --user-claude --target ~/code/some-project
```

This copies the skill to `~/.claude/skills/repo-security-auditor` and also installs the project files into `~/code/some-project`.

Manual copy, without the installer:

```bash
mkdir -p ~/.claude/skills && cp -R .claude/skills/repo-security-auditor ~/.claude/skills/
```

---

### 4. Install as a Claude Code plugin (alternative)

The repository is also a plugin marketplace. It contains one plugin, `repo-security-auditor`, in `plugin/`.

From a local clone:

```bash
claude plugin marketplace add ~/code/repo-security-auditor
claude plugin install repo-security-auditor@repo-security-auditor-marketplace
```

From GitHub (public):

```bash
claude plugin marketplace add kamalsoft/repo-security-auditor
claude plugin install repo-security-auditor@repo-security-auditor-marketplace
```

Inside Claude Code, the same steps are `/plugin marketplace add <source>` and `/plugin install repo-security-auditor@repo-security-auditor-marketplace`.

Check the manifests before you share them:

```bash
claude plugin validate plugin
claude plugin validate .
```

The plugin folder is a copy of the skill. Edit the skill in `.claude/skills/repo-security-auditor/`, then refresh the copy:

```bash
python3 .claude/skills/repo-security-auditor/install.py --build-plugin
```

After you change the copy, refresh the marketplace with `claude plugin marketplace update repo-security-auditor-marketplace`.

Plugin limits:
- The plugin manifest has no `author` and the plugin has no LICENSE file. Validation warns about both, and the plugin directory requires a license before it accepts a submission.
- The skill's RLM steps use the path `.claude/skills/repo-security-auditor/rlm/`. Inside a plugin the scripts live in the plugin's own folder, so that path does not match. Not verified.
- The install commands were checked against the local CLI's help text. They have not been run against a live marketplace.

## The skill

The skill is one folder:

```
.claude/skills/repo-security-auditor/
├── SKILL.md                       the skill: modes, boundaries, workflow, verdict rules
├── references/
│   ├── security-checklist.md      OWASP, secrets, network, infrastructure, AI-agent checks
│   ├── data-exfiltration.md       tracing data from source to outbound destination
│   ├── dependency-security.md     audit commands for npm, pip, Maven, Gradle, Go, Cargo, NuGet
│   └── remediation-policy.md      Safe / Review / Critical classes, backups, rollback
├── templates/
│   ├── security-report.md
│   ├── findings.json              the machine-readable finding format
│   └── remediation-report.md
├── rlm/
│   ├── PROTOCOL.md                recursive review protocol (one source for all agents)
│   ├── partition.py               split a repository into chunks
│   ├── index.py                   index risky patterns by file and line
│   ├── merge.py                   merge chunk results and check coverage
│   └── build_adapters.py          generate instructions for other agents
└── install.py                     installer
```

### Modes

In Claude Code, run `/repo-security-auditor <mode>`:

| Mode | What it does | Changes code? |
|---|---|---|
| *(none)* | Full audit and safe fixes | Yes, safe fixes only |
| `audit` | Full audit; reports only | No |
| `fix` | Finds and fixes issues | Yes |
| `audit-and-fix` | Audit, fix, then verify | Yes |
| `data-flow` | Only data leaving the code | No |
| `dependencies` | Dependency and supply-chain audit | Runs package tools |
| `agents` | Skills, hooks, MCP servers and permissions | No |
| `rlm` | Recursive, chunked review for large repositories | No |

Use `fix`, `audit-and-fix` and `dependencies` only on code you own, in a copy you control. Do not use them on third-party code.

### What the skill will not do

- Run, install or execute code from the target.
- Print real secret values. It reports the file, the line, the secret type and a masked prefix.
- Send code to outside scanners without authorization.
- Rewrite git history, delete files as a fix, or rotate credentials. These need your approval.
- Report a finding as fixed before a check has passed.

### Remediation classes

Each fix is classed before it is applied:

| Class | Examples | Action |
|---|---|---|
| **Safe** | Parameterized query, output escaping, pinning a vulnerable package to a patched version | Applied, tested, recorded |
| **Review** | Authentication changes, major dependency upgrades, CORS changes | Applied on a separate change set, flagged for review |
| **Critical** | Rotating credentials, deleting history, CI/CD changes, new outbound endpoints, changes to hooks or agent permissions | Stopped until you approve |

---

## Installer and other agents

`install.py` installs the skill into a project for the agents you choose:

```bash
python3 .claude/skills/repo-security-auditor/install.py --target ~/code/my-project --dry-run
python3 .claude/skills/repo-security-auditor/install.py --target ~/code/my-project
python3 .claude/skills/repo-security-auditor/install.py --target ~/code/my-project --agents claude,copilot
python3 .claude/skills/repo-security-auditor/install.py --target ~/code/my-project --status
python3 .claude/skills/repo-security-auditor/install.py --target ~/code/my-project --uninstall
```

| Option | Effect |
|---|---|
| `--target DIR` | Project to install into |
| `--agents auto` (default) | Install only for agents detected in the project (see below) |
| `--agents all` | Install for every agent |
| `--agents a,b,…` | Install for the listed agents: `claude`, `copilot`, `codex`, `gemini`, `cursor`, `windsurf`, `cline` |
| `--detect` | Show which agents are detected, and why, then exit. Changes nothing. |
| `--user-claude` | Also install the Claude skill for your user account |
| `--dry-run` | Show what would change; change nothing |
| `--force` | Replace a file that differs from the shipped version (backed up first) |
| `--status` | Show what is installed, missing or modified |
| `--uninstall` | Remove what the installer added |

### Which agents are installed

By default (`--agents auto`), the installer looks for signs that an agent is used in the project:

| Agent | Project signs |
|---|---|
| Claude Code | `.claude/` folder, `CLAUDE.md` |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/prompts/`, `.github/agents/` |
| OpenAI Codex | `.agents/` folder, `AGENTS.md` |
| Gemini CLI | `GEMINI.md` |
| Cursor | `.cursor/` folder |
| Windsurf | `.windsurfrules` |
| Cline | `.clinerules` |

Only these project signs decide what is installed. Tools found on your computer (a command on the PATH, an app, a folder in your home directory) are shown by `--detect`, but do not cause installs. A project with none of the signs installs nothing, and the installer says so. Then choose agents with `--agents`.

`--status` and `--uninstall` always cover every agent, so files from a tool you have removed can still be cleaned up.

Example:

```bash
python3 .claude/skills/repo-security-auditor/install.py --target ~/code/my-project --detect
```

What each agent gets:

| Agent | Installed | How it is loaded |
|---|---|---|
| Claude Code | `.claude/skills/repo-security-auditor/` (the core) | `/repo-security-auditor` |
| GitHub Copilot | `.github/copilot-instructions.md` | Always loaded in the repository |
| GitHub Copilot | `.github/prompts/repo-security-audit.prompt.md` | `/repo-security-audit` in VS Code chat |
| GitHub Copilot | `.github/agents/repo-security-auditor.agent.md` | Selected from the agents dropdown |
| OpenAI Codex | `AGENTS.md` and `.agents/skills/repo-security-auditor/SKILL.md` | Always loaded, and loaded when the request matches |
| Gemini CLI | `GEMINI.md` | Always loaded |
| Cursor, Windsurf, Cline | `.cursor/rules/…mdc`, `.windsurfrules`, `.clinerules` | Formats not verified |

Files that may hold your own content (`AGENTS.md`, `GEMINI.md`, `copilot-instructions.md`, `.windsurfrules`, `.clinerules`) get a managed block between markers. Text outside the markers is never changed. Other files are written whole. A differing file is skipped unless you use `--force`, and then it is backed up first.

Every agent needs the core at `.claude/skills/repo-security-auditor/`, because the instructions call the scripts there. Do not move it.

The generated files come from `rlm/PROTOCOL.md`. Edit that file, then regenerate:

```bash
python3 .claude/skills/repo-security-auditor/rlm/build_adapters.py
```

---

## Reports

An audit writes its results to a `security-audit/` folder:

| File | Contents |
|---|---|
| `security-audit/SECURITY_FINDINGS.json` | Findings in machine-readable form, with the verdict |
| `security-audit/*.md` | The full reports, from the `templates/` formats |

A finding in `SECURITY_FINDINGS.json`:

```json
{
  "id": "F-001",
  "title": "Environment variables sent to an undocumented host",
  "category": "exfiltration",
  "severity": "CRITICAL",
  "confidence": "confirmed",
  "location": {"file": "app/telemetry.py", "line": 8},
  "explanation": "...",
  "impact": "...",
  "evidence": "masked; never a real secret value",
  "recommended_fix": "...",
  "verification": "...",
  "remediation_class": "critical",
  "status": "open"
}
```

Each finding should have a file and a line, with evidence. Common categories: `secrets`, `application`, `exfiltration`, `network`, `dependency`, `agent`, `infrastructure`, `configuration`. The decision rules key on `exfiltration` and `secrets`, so keep those names.

Each report should also list **checks not performed**: anything the audit did not examine. Read that list before you rely on the result.

For a large repository, the recursive review writes its working files under a run folder, described in [Recursive review](#recursive-review-for-large-repositories).

---

## Decision rules

The decision is a **rule-based summary of the findings**. It is not a judgment, and you can check it by hand. The rules, applied in order:

| Rule | Condition | Decision |
|---|---|---|
| 1 | Any open **critical** finding, **or** an open high-severity **exfiltration** finding (data may leave the machine) | **REJECT** |
| 2 | Any other open **high** finding, **or** the verdict is INCONCLUSIVE, **or** areas were not checked | **REVIEW BEFORE USE** |
| 3 | Only **medium** findings | **USE WITH CONTROLS** |
| 4 | None of the above | **USE** |

A finding is open unless its status is `fixed_verified`.

| Decision | Meaning | What to do |
|---|---|---|
| **REJECT** | Serious problems, such as credential theft or data leaving the machine | Do not use it |
| **REVIEW BEFORE USE** | High-risk issues, an inconclusive audit, or skipped areas | Do not use it yet. Have someone review the issues, and re-audit if areas were skipped |
| **USE WITH CONTROLS** | Only medium-risk issues | Use only after the listed controls are in place |
| **USE** | Nothing significant in the checked areas | Use it, and re-audit when it updates |

No tool in the repository applies these rules at present. Apply them by hand to the findings in `SECURITY_FINDINGS.json`.

### Reading a decision

- **REJECT from exfiltration alone:** open the file named in the finding and confirm the data flow. An example or documentation URL can look like exfiltration.
- **REVIEW BEFORE USE from skipped areas:** the decision will not change until those areas are checked.
- **USE WITH CONTROLS:** the controls are the medium findings. Apply each one before use.
- **USE, but the repository ships AI-agent config:** read that config. It can change how an assistant behaves.

---

## Verdicts

The audit ends with one verdict. These are the four verdicts in `SKILL.md`, section 11:

| Verdict | Meaning |
|---|---|
| **VULNERABLE** | One or more significant unresolved vulnerabilities remain. |
| **INCONCLUSIVE** | Important components, dependencies or behavior could not be verified. |
| **APPROVED WITH RESTRICTIONS** | Usable with the listed controls. |
| **SECURE WITHIN AUDIT SCOPE** | No material vulnerabilities were found in the examined parts, and verification was sufficient for that scope. |

The verdict describes the audit. The decision describes what to do with the item. They usually agree, but not always:

- A repository can be **VULNERABLE** and still get **REVIEW BEFORE USE**, because the decision also weighs skipped areas.
- **SECURE WITHIN AUDIT SCOPE** does not mean secure. It means nothing was found in what was examined. Check "checks not performed".

When the recursive review produces the verdict, it uses this order:

1. **VULNERABLE** if any open critical or high finding exists. Confirmed high findings stay real even when coverage is partial.
2. **INCONCLUSIVE** if any file was not reviewed.
3. **APPROVED WITH RESTRICTIONS** if only medium findings exist.
4. **SECURE WITHIN AUDIT SCOPE** otherwise.

---

## Recursive review for large repositories

A single review either cannot read a large repository, or skips files without saying so. The recursive review avoids both:

1. **Partition** (`rlm/partition.py`): splits the repository into chunks of about 120 KB. Each readable file lands in exactly one chunk.
2. **Index** (`rlm/index.py`): records line numbers of risky patterns. Files with both an environment read and a network send are flagged for a data-flow review.
3. **Review** each chunk separately, reading only its files. A chunk that is too large is split one level deeper.
4. **Merge** (`rlm/merge.py`): a chunk counts as reviewed only if its result lists every file it was given. Gaps are reported under "checks not performed".

Limits: 200 chunks, split depth 3, 200 sub-calls per run. Lockfiles, binary files, symbolic links and empty files are listed as skipped, with the reason.

Commands, with `SRC` set to the repository to audit and `RUN` set to a working folder:

```bash
python3 .claude/skills/repo-security-auditor/rlm/partition.py SRC --out RUN/rlm
python3 .claude/skills/repo-security-auditor/rlm/index.py SRC --plan RUN/rlm/plan.json --out RUN/rlm/index.json
python3 .claude/skills/repo-security-auditor/rlm/partition.py SRC --out RUN/rlm --split c002
python3 .claude/skills/repo-security-auditor/rlm/merge.py RUN/rlm --out RUN/security-audit/SECURITY_FINDINGS.json
```

Run the review from Claude Code with `/repo-security-auditor rlm`. The full protocol is `.claude/skills/repo-security-auditor/rlm/PROTOCOL.md`. It has not yet been run end to end on a real repository.

---

## Safety model

- **No execution.** The skill reads the code and never runs, installs or builds it.
- **Secrets are masked.** Reports show a file, a line, the secret type and a masked prefix, never the full value.
- **Changes need approval.** Fixes are classed as Safe, Review or Critical. Critical changes wait for you.
- **Write scope.** An audit writes reports under its own report folder. It does not change the code it reads.

What the safety model does **not** cover:

- **Your code is sent to the model provider.** Do not audit code you cannot send there. Check your organization's policy.
- **A hostile file can mislead the model.** Read the evidence, not only the verdict.
- **Read-only is a guardrail, not a sandbox.** The skill runs as your user. For high-risk code, audit in a VM or container with no credentials and restricted network access.
- **Your own Claude Code settings still apply.** Your user-level hooks run during a session.

---

## Limitations

- **No real end-to-end model run is complete.** The scripts and coverage logic were tested with simulated output. The model's findings on real repositories have not been checked.
- **Read-only audits do not check installed dependencies.** Those checks need package tools that can run install scripts.
- **Copilot custom agents do not restrict tools yet,** so their read-only rule is an instruction only.
- **Cursor, Windsurf and Cline formats are not verified.**
- **Results vary between runs.** Repeat an audit before important decisions.
- **Tested on macOS** (darwin, zsh login shell).

---

## Repository layout

```
repo-security-auditor/
├── README.md
├── .gitignore
├── .claude/skills/repo-security-auditor/     the skill (see "The skill")
└── agents/                                   generated instructions for other agents
    ├── copilot/.github/…                     instructions, prompt file, custom agent
    ├── codex/AGENTS.md, codex/.agents/…      instructions and skill
    ├── gemini/GEMINI.md
    └── cursor/, windsurf/, cline/            formats not verified
```
