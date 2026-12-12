#!/usr/bin/env python3
"""RLM step 1: split an exported repository into bounded, prioritized chunks.

Usage:
  partition.py SRC --out RLM_DIR [--budget-kb 120] [--max-chunks 200]
  partition.py SRC --out RLM_DIR --split CHUNK_ID [--max-depth 3]

Writes:
  RLM_DIR/plan.json          all chunks, with priority, bytes and depth
  RLM_DIR/chunks/<id>.txt    one repo-relative path per line
  RLM_DIR/skipped.json       files not sent to a reviewer, with the reason

Every readable file appears in exactly one chunk. Stdlib only. Never executes anything.
"""
import argparse
import json
import os
import sys

MAX_FILE_BYTES = 1_000_000
LOCKFILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb", "poetry.lock",
    "uv.lock", "Pipfile.lock", "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock",
    "packages.lock.json",
}
PRIORITY3_NAMES = {
    "package.json", "Dockerfile", "docker-compose.yml", "requirements.txt", "pyproject.toml",
    "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "setup.py", ".env",
}
LOW_PARTS = {"test", "tests", "__tests__", "spec", "fixtures", "docs", "doc", "examples", "example"}


def priority(rel):
    parts = rel.split("/")
    name = parts[-1]
    if rel.startswith(".github/workflows/") or name in PRIORITY3_NAMES:
        return 3
    if any(p.startswith("__UNTRUSTED__") for p in parts):
        return 3
    if name.lower().endswith(".md") or any(p.lower() in LOW_PARTS for p in parts[:-1]):
        return 1
    return 2


def is_binary(path):
    with open(path, "rb") as fh:
        return b"\0" in fh.read(4096)


def scan(src):
    """Return (readable, skipped). readable: list of (rel, size); skipped: list of dicts."""
    readable, skipped = [], []
    for d, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if x != ".git")
        for name in sorted(files):
            full = os.path.join(d, name)
            rel = os.path.relpath(full, src).replace(os.sep, "/")
            if os.path.islink(full):
                skipped.append({"file": rel, "reason": "symbolic link"})
                continue
            size = os.path.getsize(full)
            if name in LOCKFILES:
                skipped.append({"file": rel, "reason": "lockfile: checked by dependency tools, not read"})
            elif size > MAX_FILE_BYTES:
                skipped.append({"file": rel, "reason": f"larger than {MAX_FILE_BYTES} bytes"})
            elif size == 0:
                skipped.append({"file": rel, "reason": "empty file"})
            elif is_binary(full):
                skipped.append({"file": rel, "reason": "binary file"})
            else:
                readable.append((rel, size))
    return readable, skipped


def pack(items, budget):
    """Greedy, order-preserving packing: chunks are contiguous runs of sorted paths."""
    chunks, current, used = [], [], 0
    for rel, size in items:
        if current and used + size > budget:
            chunks.append(current)
            current, used = [], 0
        current.append((rel, size))
        used += size
    if current:
        chunks.append(current)
    return chunks


def make_chunk(chunk_id, files, parent=None):
    depth = chunk_id.count(".")
    return {
        "id": chunk_id,
        "parent": parent,
        "depth": depth,
        "files": [rel for rel, _ in files],
        "bytes": sum(size for _, size in files),
        "priority": max(priority(rel) for rel, _ in files),
    }


def write_chunk_file(rlm_dir, chunk):
    path = os.path.join(rlm_dir, "chunks", chunk["id"] + ".txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(chunk["files"]) + "\n")


def do_plan(src, out, budget, max_chunks):
    readable, skipped = scan(src)
    groups = pack(readable, budget)
    if len(groups) > max_chunks:
        sys.exit(f"error: {len(groups)} chunks exceeds --max-chunks {max_chunks}; raise the budget or the limit")
    os.makedirs(os.path.join(out, "chunks"), exist_ok=True)
    chunks = [make_chunk(f"c{i + 1:03d}", g) for i, g in enumerate(groups)]
    plan = {"src": os.path.abspath(src), "budget_kb": budget // 1024, "chunks": chunks,
            "files_total": len(readable), "skipped_count": len(skipped)}
    for c in chunks:
        write_chunk_file(out, c)
    write_json(out, "plan.json", plan)
    write_json(out, "skipped.json", skipped)
    print(f"chunks: {len(chunks)}  readable files: {len(readable)}  skipped: {len(skipped)}")
    return plan


def do_split(src, out, chunk_id, budget, max_depth):
    plan = read_json(out, "plan.json")
    index = next((i for i, c in enumerate(plan["chunks"]) if c["id"] == chunk_id), None)
    if index is None:
        sys.exit(f"error: no chunk {chunk_id}")
    target = plan["chunks"][index]
    if target["depth"] + 1 > max_depth:
        sys.exit(f"error: {chunk_id} is at depth {target['depth']}; max depth {max_depth} reached")
    if len(target["files"]) < 2:
        sys.exit(f"error: {chunk_id} has one file and cannot be split further")
    sizes = {rel: os.path.getsize(os.path.join(src, rel)) for rel in target["files"]}
    items = [(rel, sizes[rel]) for rel in target["files"]]
    parts = pack(items, max(budget // 2, max(sizes.values())))
    if len(parts) < 2:
        parts = [items[:len(items) // 2], items[len(items) // 2:]]
    children = [make_chunk(f"{chunk_id}.{n + 1}", part, parent=chunk_id) for n, part in enumerate(parts)]
    plan["chunks"] = plan["chunks"][:index] + children + plan["chunks"][index + 1:]
    for c in children:
        write_chunk_file(out, c)
    write_json(out, "plan.json", plan)
    print("split " + chunk_id + " into " + ", ".join(c["id"] for c in children))


def read_json(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as fh:
        return json.load(fh)


def write_json(d, name, data):
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("--out", required=True, help="RLM directory (created if missing)")
    p.add_argument("--budget-kb", type=int, default=120)
    p.add_argument("--max-chunks", type=int, default=200)
    p.add_argument("--max-depth", type=int, default=3)
    p.add_argument("--split", metavar="CHUNK_ID")
    args = p.parse_args()
    if args.split:
        do_split(args.src, args.out, args.split, args.budget_kb * 1024, args.max_depth)
    else:
        do_plan(args.src, args.out, args.budget_kb * 1024, args.max_chunks)


if __name__ == "__main__":
    main()
