#!/usr/bin/env python3
"""Install the repo-security-auditor skill into a project, for one or more AI coding agents.

Usage:
  install.py --target DIR [--agents auto | all | claude,copilot,codex,gemini,cursor,windsurf,cline]
  install.py --target DIR --detect
             [--user-claude] [--dry-run] [--force]
  install.py --target DIR [--agents ...] --uninstall
  install.py --target DIR [--agents ...] --status

What gets installed:
  - The skill core (SKILL.md, references, templates, rlm scripts) at
    <target>/.claude/skills/repo-security-auditor. Every agent needs it, because the
    generated instructions call the scripts from that path.
  - Per-agent instruction files, generated from rlm/PROTOCOL.md.

Files that other content may live in (AGENTS.md, GEMINI.md, copilot-instructions.md,
.windsurfrules, .clinerules) get a managed block between markers. Content outside the
markers is never changed. Other files are written whole. An existing file with different
content is backed up and replaced only with --force.

Existing files are backed up as <name>.bak-<timestamp> before any change.
Stdlib only.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CANON = os.path.join(".claude", "skills", "repo-security-auditor")
BEGIN = "<!-- BEGIN repo-security-auditor (managed by install.py; do not edit) -->"
END = "<!-- END repo-security-auditor -->"
AGENTS = ["claude", "copilot", "codex", "gemini", "cursor", "windsurf", "cline"]

# Files that may hold other content: managed block only.
BLOCK_FILES = {
    "copilot": [".github/copilot-instructions.md"],
    "codex": ["AGENTS.md"],
    "gemini": ["GEMINI.md"],
    "windsurf": [".windsurfrules"],
    "cline": [".clinerules"],
}
# Files this installer owns: written whole.
WHOLE_FILES = {
    "copilot": [".github/prompts/repo-security-audit.prompt.md",
                ".github/agents/repo-security-auditor.agent.md"],
    "codex": [".agents/skills/repo-security-auditor/SKILL.md"],
    "cursor": [".cursor/rules/repo-security-auditor.mdc"],
}
STAMP = datetime.now().strftime("%Y%m%d-%H%M%S")


class Log:
    def __init__(self, dry):
        self.dry = dry
        self.rows = []

    def add(self, action, path):
        self.rows.append((action, path))
        print(f"{action:<10} {path}")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text, dry):
    if dry:
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def backup(path, dry, log):
    dst = f"{path}.bak-{STAMP}"
    if not dry:
        shutil.copy2(path, dst)
    log.add("backup", dst)


def tree_hash(root):
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for name in files:
            if name.endswith(".pyc"):
                continue
            full = os.path.join(d, name)
            rel = os.path.relpath(full, root)
            with open(full, "rb") as fh:
                out[rel] = hashlib.sha256(fh.read()).hexdigest()
    return out


def generate(target_skill_path):
    """Generate agent files into a temp dir with build_adapters.py, then return that dir."""
    out = tempfile.mkdtemp(prefix="rsa-adapters-")
    subprocess.run(
        [sys.executable, os.path.join(HERE, "rlm", "build_adapters.py"),
         "--out", out, "--skill-path", target_skill_path],
        check=True, stdout=subprocess.DEVNULL,
    )
    return out


def block_text(content):
    return f"{BEGIN}\n{content.strip()}\n{END}\n"


def install_block(path, content, dry, log):
    block = block_text(content)
    if not os.path.exists(path):
        write(path, block, dry)
        return log.add("created", path)
    text = read(path)
    if BEGIN in text and END in text:
        start = text.index(BEGIN)
        end = text.index(END, start) + len(END)
        updated = text[:start] + block.rstrip("\n") + text[end:]
        if updated == text:
            return log.add("unchanged", path)
        backup(path, dry, log)
        write(path, updated, dry)
        return log.add("updated", path)
    backup(path, dry, log)
    write(path, text.rstrip("\n") + "\n\n" + block, dry)
    log.add("appended", path)


def install_whole(path, content, force, dry, log):
    if not os.path.exists(path):
        write(path, content, dry)
        return log.add("created", path)
    if read(path) == content:
        return log.add("unchanged", path)
    if not force:
        return log.add("skipped", f"{path}  (exists and differs; use --force to replace)")
    backup(path, dry, log)
    write(path, content, dry)
    log.add("replaced", path)


def install_core(target, dst_root, dry, log):
    dst = os.path.join(dst_root, CANON)
    if os.path.abspath(dst) == os.path.abspath(os.path.join(HERE, "..", "..", "..", CANON)):
        return log.add("unchanged", dst)
    if os.path.exists(dst):
        if tree_hash(dst) == tree_hash(HERE):
            return log.add("unchanged", dst)
        if not dry:
            shutil.move(dst, f"{dst}.bak-{STAMP}")
        log.add("backup", f"{dst}.bak-{STAMP}")
    if not dry:
        shutil.copytree(HERE, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    log.add("installed", dst)


def uninstall(target, agents, dry, log):
    gen = generate(CANON)
    for agent in agents:
        for rel in BLOCK_FILES.get(agent, []):
            path = os.path.join(target, rel)
            if not os.path.exists(path):
                continue
            text = read(path)
            if BEGIN not in text:
                continue
            start = text.index(BEGIN)
            end = text.index(END, start) + len(END)
            remaining = (text[:start] + text[end:]).strip()
            if remaining:
                write(path, remaining + "\n", dry)
                log.add("removed", f"block in {path}")
            else:
                if not dry:
                    os.remove(path)
                log.add("deleted", path)
        for rel in WHOLE_FILES.get(agent, []):
            path = os.path.join(target, rel)
            if not os.path.exists(path):
                continue
            if read(path) == read(os.path.join(gen, agent, rel)):
                if not dry:
                    os.remove(path)
                log.add("deleted", path)
            else:
                log.add("kept", f"{path}  (modified by you; not removed)")
    if "claude" in agents or agents:
        core = os.path.join(target, CANON)
        if os.path.exists(core):
            if tree_hash(core) == tree_hash(HERE):
                if not dry:
                    shutil.rmtree(core)
                log.add("deleted", core)
            else:
                log.add("kept", f"{core}  (modified by you; not removed)")
    shutil.rmtree(gen, ignore_errors=True)


def status(target, agents):
    gen = generate(CANON)
    for agent in agents:
        for rel in BLOCK_FILES.get(agent, []):
            path = os.path.join(target, rel)
            state = "missing"
            if os.path.exists(path):
                state = "installed" if BEGIN in read(path) else "not installed"
            print(f"{state:<14} {path}")
        for rel in WHOLE_FILES.get(agent, []):
            path = os.path.join(target, rel)
            if not os.path.exists(path):
                state = "missing"
            elif read(path) == read(os.path.join(gen, agent, rel)):
                state = "installed"
            else:
                state = "modified"
            print(f"{state:<14} {path}")
    core = os.path.join(target, CANON)
    if os.path.exists(core):
        same = tree_hash(core) == tree_hash(HERE)
        print(f"{'installed' if same else 'modified':<14} {core}")
    else:
        print(f"{'missing':<14} {core}")
    shutil.rmtree(gen, ignore_errors=True)


def detect_agents(target):
    """Which agents are in use, from two kinds of evidence.

    project: files or folders in the target project. Only these decide what auto-install does.
    machine: a command on PATH, an app, or a folder in your home directory. Shown by --detect,
             and never used to install into a project by itself.

    Returns {agent: {"project": [reasons], "machine": [reasons]}}. Signals are evidence, not proof.
    """
    home = os.path.expanduser("~")

    def here(*parts):
        return os.path.exists(os.path.join(target, *parts))

    def on_machine(*parts):
        return os.path.exists(os.path.join(home, *parts))

    def command(name):
        return shutil.which(name) is not None

    def app(name):
        return os.path.exists(f"/Applications/{name}.app")

    # (scope, label, present)
    signals = {
        "claude": [("project", "project .claude folder", here(".claude")),
                   ("project", "project CLAUDE.md", here("CLAUDE.md")),
                   ("machine", "claude command on PATH", command("claude")),
                   ("machine", "~/.claude folder", on_machine(".claude"))],
        "copilot": [("project", "project .github/copilot-instructions.md", here(".github", "copilot-instructions.md")),
                    ("project", "project .github/prompts or .github/agents",
                     here(".github", "prompts") or here(".github", "agents")),
                    ("machine", "VS Code command on PATH", command("code")),
                    ("machine", "~/.copilot folder", on_machine(".copilot"))],
        "codex": [("project", "project .agents folder", here(".agents")),
                  ("project", "project AGENTS.md", here("AGENTS.md")),
                  ("machine", "codex command on PATH", command("codex")),
                  ("machine", "~/.codex folder", on_machine(".codex"))],
        "gemini": [("project", "project GEMINI.md", here("GEMINI.md")),
                   ("machine", "gemini command on PATH", command("gemini")),
                   ("machine", "~/.gemini folder", on_machine(".gemini"))],
        "cursor": [("project", "project .cursor folder", here(".cursor")),
                   ("machine", "cursor command on PATH", command("cursor")),
                   ("machine", "Cursor application", app("Cursor")),
                   ("machine", "~/.cursor folder", on_machine(".cursor"))],
        "windsurf": [("project", "project .windsurfrules", here(".windsurfrules")),
                     ("machine", "windsurf command on PATH", command("windsurf")),
                     ("machine", "Windsurf application", app("Windsurf"))],
        "cline": [("project", "project .clinerules", here(".clinerules"))],
    }
    found = {}
    for agent, checks in signals.items():
        entry = {"project": [], "machine": []}
        for scope, label, ok in checks:
            if ok:
                entry[scope].append(label)
        if entry["project"] or entry["machine"]:
            found[agent] = entry
    return found


def build_plugin(dry):
    """Copy the skill into the Claude Code plugin at <repo>/plugin/skills/repo-security-auditor.

    The plugin is a copy: edit the skill under .claude/skills/, then run this again.
    """
    repo_root = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    plugin_skill = os.path.join(repo_root, "plugin", "skills", "repo-security-auditor")
    manifest = os.path.join(repo_root, "plugin", ".claude-plugin", "plugin.json")
    if not os.path.exists(manifest):
        sys.exit(f"error: plugin manifest missing: {manifest}")
    if os.path.exists(plugin_skill) and tree_hash(plugin_skill) == tree_hash(HERE):
        print(f"unchanged  {plugin_skill}")
        return
    print(("would copy " if dry else "copied     ") + f"{HERE} -> {plugin_skill}")
    if not dry:
        if os.path.exists(plugin_skill):
            shutil.rmtree(plugin_skill)
        shutil.copytree(HERE, plugin_skill, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--build-plugin", action="store_true",
                   help="copy the skill into plugin/skills/ in this repository (for the Claude plugin)")
    p.add_argument("--target", help="project folder to install into")
    p.add_argument("--agents", default="auto",
                   help="auto (default: detected agents), all, or a comma list from: " + ", ".join(AGENTS))
    p.add_argument("--detect", action="store_true", help="show which agents are detected and exit")
    p.add_argument("--user-claude", action="store_true",
                   help="also install the Claude skill for your user account (~/.claude/skills)")
    p.add_argument("--dry-run", action="store_true", help="show what would change; change nothing")
    p.add_argument("--force", action="store_true", help="replace whole files that differ (backed up first)")
    p.add_argument("--uninstall", action="store_true", help="remove what this installer added")
    p.add_argument("--status", action="store_true", help="show what is installed")
    args = p.parse_args()

    if args.build_plugin:
        return build_plugin(args.dry_run)

    if args.agents in ("auto", "all"):
        agents = args.agents
    else:
        agents = [a.strip() for a in args.agents.split(",") if a.strip()]
        bad = [a for a in agents if a not in AGENTS]
        if bad:
            p.error(f"unknown agent(s): {', '.join(bad)}")

    if args.user_claude and not (args.uninstall or args.status):
        home = os.path.expanduser("~")
        log = Log(args.dry_run)
        print(f"Claude skill for this user ({home}):")
        install_core(home, home, args.dry_run, log)

    if not args.target:
        if args.user_claude:
            return
        p.error("--target is required")
    target = os.path.abspath(os.path.expanduser(args.target))
    if not os.path.isdir(target):
        p.error(f"target is not a directory: {target}")

    detected = detect_agents(target)
    if args.detect:
        print(f"Agents detected for {target}")
        print("(project = files in this project; machine = installed on this computer)")
        for agent in AGENTS:
            entry = detected.get(agent, {"project": [], "machine": []})
            parts = []
            if entry["project"]:
                parts.append("project: " + "; ".join(entry["project"]))
            if entry["machine"]:
                parts.append("machine: " + "; ".join(entry["machine"]))
            print(f"  {agent:<9} {' | '.join(parts) if parts else 'not detected'}")
        return

    if agents == "all":
        agents = AGENTS
    elif agents == "auto":
        if args.status or args.uninstall:
            # Cover every agent, so files from a tool you have since removed can still be cleaned up.
            agents = AGENTS
        else:
            agents = [a for a in AGENTS if a in detected and detected[a]["project"]]
            if not agents:
                print(f"No agents detected in {target}.")
                print("Auto-install looks for agent files in the project. To install anyway, use")
                print("--agents claude,copilot,... or --agents all. See what was found with --detect.")
                return
            print("Installing for agents detected in this project: " + ", ".join(agents))
            for a in agents:
                print(f"  {a}: " + "; ".join(detected[a]["project"]))
            print()

    if args.status:
        return status(target, agents)

    log = Log(args.dry_run)
    if args.uninstall:
        uninstall(target, agents, args.dry_run, log)
        return

    print(f"Target: {target}" + ("  (dry run)" if args.dry_run else ""))
    install_core(target, target, args.dry_run, log)
    gen = generate(CANON)
    try:
        for agent in agents:
            for rel in BLOCK_FILES.get(agent, []):
                install_block(os.path.join(target, rel), read(os.path.join(gen, agent, rel)), args.dry_run, log)
            for rel in WHOLE_FILES.get(agent, []):
                install_whole(os.path.join(target, rel), read(os.path.join(gen, agent, rel)),
                              args.force, args.dry_run, log)
    finally:
        shutil.rmtree(gen, ignore_errors=True)

    print()
    print("Next: run the skill from this project, or use the scripts in " + CANON + "/rlm/.")
    print("Check later with: install.py --target " + target + " --status")


if __name__ == "__main__":
    main()
