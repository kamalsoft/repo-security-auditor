#!/usr/bin/env python3
"""Generate instruction files for other AI coding agents from rlm/PROTOCOL.md.

Usage: build_adapters.py [--out agents/] [--skill-path .claude/skills/repo-security-auditor]

Edit PROTOCOL.md, then re-run this script. Do not edit the generated files.
Each adapter is written where that agent looks for project instructions. Paths marked
"unverified" were not confirmed against current agent documentation; check them before use.
"""
import argparse
import os

HERE = os.path.dirname(os.path.abspath(__file__))

HEADER = (
    "<!-- Generated from rlm/PROTOCOL.md by build_adapters.py. Edit the source, not this file. -->\n\n"
    "# Repository security audit (recursive review)\n\n"
    "Use this when asked to audit, scan or review a repository for security problems.\n"
    "The scanner scripts live in `{skill}/rlm/`. Run them with `python3`. They are read-only\n"
    "over the target and write only where told.\n\n"
)

# (relative path, frontmatter or "", verified?)
TARGETS = {
    "copilot": [
        # Always loaded in every chat for the repo.
        (".github/copilot-instructions.md", "", True),
        # Invoked by hand as /repo-security-audit in VS Code chat.
        (".github/prompts/repo-security-audit.prompt.md",
         "---\ndescription: Recursive, read-only security audit of this repository (RLM protocol)\n---\n\n", True),
        # Selectable persona in the Copilot Chat agents dropdown.
        (".github/agents/repo-security-auditor.agent.md",
         "---\ndescription: Security auditor for repositories and third-party code. Read-only.\n---\n\n", True),
    ],
    "codex": [
        ("AGENTS.md", "", True),
        (".agents/skills/repo-security-auditor/SKILL.md",
         "---\nname: repo-security-auditor\n"
         "description: Recursive, read-only security audit of a repository. Use for audit, scan or review requests.\n"
         "---\n\n", True),
    ],
    "gemini": [
        ("GEMINI.md", "", True),
    ],
    "cursor": [
        (".cursor/rules/repo-security-auditor.mdc",
         "---\ndescription: Recursive, read-only security audit of a repository\nalwaysApply: false\n---\n\n", False),
    ],
    "windsurf": [
        (".windsurfrules", "", False),
    ],
    "cline": [
        (".clinerules", "", False),
    ],
}


def main():
    p = argparse.ArgumentParser()
    # HERE is <repo>/.claude/skills/repo-security-auditor/rlm, so the repo root is four levels up.
    repo_root = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
    p.add_argument("--out", default=os.path.join(repo_root, "agents"))
    p.add_argument("--skill-path", default=".claude/skills/repo-security-auditor")
    args = p.parse_args()

    with open(os.path.join(HERE, "PROTOCOL.md"), encoding="utf-8") as fh:
        protocol = fh.read()
    body = HEADER.format(skill=args.skill_path) + protocol.replace("<skill>", args.skill_path)

    written = []
    for agent, files in TARGETS.items():
        for rel, frontmatter, verified in files:
            path = os.path.join(args.out, agent, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(frontmatter + body)
            written.append((path, verified))

    for path, verified in written:
        print(("ok        " if verified else "unverified") + "  " + os.path.relpath(path))


if __name__ == "__main__":
    main()
