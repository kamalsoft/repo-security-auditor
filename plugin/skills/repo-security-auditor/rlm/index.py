#!/usr/bin/env python3
"""RLM step 2: index risky patterns per file, so reviewers start from evidence.

Usage: index.py SRC --plan RLM_DIR/plan.json --out RLM_DIR/index.json

Records line numbers and category names only. Code text is never written to the index.
Stdlib only. Never executes anything from the target.
"""
import argparse
import json
import os
import re

PATTERNS = {
    "sensitive_read": re.compile(
        r"process\.env|os\.environ|os\.getenv|System\.getenv|os\.Getenv|"
        r"expanduser\(|\.ssh/|id_rsa|\.aws/|\.npmrc|\.netrc|keychain|document\.cookie|localStorage"),
    "network_sink": re.compile(
        r"\bfetch\(|axios|\brequests\.(get|post|put|request)|httpx|urllib|http\.request|"
        r"net/http|reqwest|XMLHttpRequest|WebSocket|sendBeacon|socket\.connect|\bcurl\b|\bwget\b"),
    "exec_sink": re.compile(
        r"os\.system|subprocess|child_process|\bexec\(|\bspawn\(|Runtime\.getRuntime|shell=True"),
    "unsafe_deserialize": re.compile(
        r"pickle\.loads?|yaml\.load\(|unserialize\(|\beval\(|new Function\("),
}
MAX_FILE_BYTES = 1_000_000
MAX_LINES_PER_CATEGORY = 20


def is_binary(raw):
    return b"\0" in raw[:4096]


def index_file(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    if is_binary(raw):
        return None
    text = raw.decode("utf-8", errors="ignore")
    hits = {}
    for line_no, line in enumerate(text.splitlines(), start=1):
        for category, rx in PATTERNS.items():
            if rx.search(line):
                hits.setdefault(category, [])
                if len(hits[category]) < MAX_LINES_PER_CATEGORY:
                    hits[category].append(line_no)
    return hits


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("--plan", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    with open(args.plan, encoding="utf-8") as fh:
        plan = json.load(fh)
    files = sorted({f for chunk in plan["chunks"] for f in chunk["files"]})

    per_file, flow = {}, []
    for rel in files:
        path = os.path.join(args.src, rel)
        if os.path.getsize(path) > MAX_FILE_BYTES:
            continue
        hits = index_file(path)
        if not hits:
            continue
        per_file[rel] = hits
        if "sensitive_read" in hits and "network_sink" in hits:
            flow.append(rel)

    index = {"files_indexed": len(per_file), "flow_candidates": flow, "files": per_file}
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(index, fh, indent=2)
    print(f"indexed {len(per_file)} file(s); flow candidates: {len(flow)}")


if __name__ == "__main__":
    main()
