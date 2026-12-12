#!/usr/bin/env python3
"""RLM step 5: merge chunk results into SECURITY_FINDINGS.json, with a coverage check.

Usage: merge.py RLM_DIR --out SECURITY_FINDINGS.json

A chunk counts as reviewed only if its result has status "done" and its files_read covers
every file in the chunk. Only leaf chunks (those with no children after a split) count.
Stdlib only.
"""
import argparse
import json
import os
from collections import Counter

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def sev_rank(finding):
    s = str(finding.get("severity", "INFO")).upper()
    return SEVERITY_ORDER.index(s) if s in SEVERITY_ORDER else len(SEVERITY_ORDER)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("rlm_dir")
    p.add_argument("--out", required=True)
    args = p.parse_args()

    plan = load_json(os.path.join(args.rlm_dir, "plan.json"))
    if plan is None:
        raise SystemExit("error: plan.json not found; run partition.py first")
    skipped = load_json(os.path.join(args.rlm_dir, "skipped.json"), [])

    results = {}
    results_dir = os.path.join(args.rlm_dir, "results")
    if os.path.isdir(results_dir):
        for name in os.listdir(results_dir):
            if name.endswith(".json"):
                res = load_json(os.path.join(results_dir, name))
                if res and res.get("chunk"):
                    results[res["chunk"]] = res

    chunks = plan["chunks"]
    parents = {c["parent"] for c in chunks if c.get("parent")}
    leaves = [c for c in chunks if c["id"] not in parents]

    reviewed, pending = [], []
    for c in leaves:
        res = results.get(c["id"])
        if res is None:
            pending.append({"id": c["id"], "reason": "no result file", "files": c["files"]})
        elif res.get("status") != "done":
            pending.append({"id": c["id"], "reason": f"status '{res.get('status')}'", "files": c["files"]})
        elif not set(c["files"]).issubset(set(res.get("files_read", []))):
            missing = sorted(set(c["files"]) - set(res.get("files_read", [])))
            pending.append({"id": c["id"], "reason": f"{len(missing)} file(s) not read", "files": missing})
        else:
            reviewed.append(c)

    files_total = sum(len(c["files"]) for c in leaves)
    files_reviewed = sum(len(c["files"]) for c in reviewed)
    coverage = round(100.0 * files_reviewed / files_total, 1) if files_total else 100.0

    # Collect and deduplicate findings from reviewed chunks only.
    merged = {}
    warnings = []
    for c in reviewed:
        res = results[c["id"]]
        for f in res.get("findings", []):
            key = (str(f.get("file", "")), str(f.get("category", "")).lower(),
                   str(f.get("title", "")).strip().lower()[:80])
            if not f.get("file"):
                warnings.append(f"finding without a file in {c['id']}: {f.get('title', '?')}")
            if f.get("file") and f["file"] not in res.get("files_read", []):
                warnings.append(f"{c['id']} reported {f['file']}, which it did not read")
            if key not in merged or sev_rank(f) < sev_rank(merged[key]):
                merged[key] = dict(f)
    findings = sorted(merged.values(), key=sev_rank)
    for i, f in enumerate(findings, start=1):
        f["id"] = f"F-{i:03d}"
        f.setdefault("status", "open")
        f.setdefault("location", {"file": f.get("file", ""), "line": f.get("line")})

    open_high = [f for f in findings if str(f.get("severity", "")).upper() in ("CRITICAL", "HIGH")]
    open_medium = [f for f in findings if str(f.get("severity", "")).upper() == "MEDIUM"]
    if open_high:
        verdict = "VULNERABLE"
    elif coverage < 100.0:
        verdict = "INCONCLUSIVE"
    elif open_medium:
        verdict = "APPROVED WITH RESTRICTIONS"
    else:
        verdict = "SECURE WITHIN AUDIT SCOPE"

    checks_not_performed = []
    for item in pending:
        sample = ", ".join(item["files"][:3]) + (" ..." if len(item["files"]) > 3 else "")
        checks_not_performed.append({
            "area": f"chunk {item['id']} ({len(item['files'])} file(s): {sample})",
            "reason": f"not reviewed: {item['reason']}",
        })
    for reason, count in Counter(s.get("reason", "?") for s in skipped).items():
        checks_not_performed.append({"area": f"{count} file(s) skipped", "reason": reason})

    sub_calls = len(results)
    doc = {
        "repository": os.path.basename(plan.get("src", "repository")),
        "verdict": verdict,
        "mode": "audit (RLM)",
        "findings": findings,
        "rlm": {
            "chunks_total": len(leaves),
            "chunks_reviewed": len(reviewed),
            "files_total": files_total,
            "files_reviewed": files_reviewed,
            "coverage_percent": coverage,
            "sub_calls": sub_calls,
            "warnings": warnings[:50],
        },
        "checks_not_performed": checks_not_performed,
        "data_flows": [],
        "approvals_required": [],
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2)
    with open(os.path.join(args.rlm_dir, "pending.json"), "w", encoding="utf-8") as fh:
        json.dump(pending, fh, indent=2)

    print(f"coverage: {files_reviewed}/{files_total} files ({coverage}%), "
          f"chunks reviewed {len(reviewed)}/{len(leaves)}, pending {len(pending)}")
    print(f"findings: {len(findings)}  verdict: {verdict}")


if __name__ == "__main__":
    main()
