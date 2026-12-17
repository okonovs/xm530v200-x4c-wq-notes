"""Check an extracted init.d directory against a separately reviewed selection.

Read only. No shell, target execution or boot authorization. Each selected file
must be pinned to a SHA-256 digest after review of all conditional paths.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat


def audit(directory, manifest, reviewed):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("expected an ordinary init.d directory")
    if not isinstance(reviewed, dict) or not reviewed:
        raise ValueError("missing reviewed digest map")
    for name, digest in reviewed.items():
        if not re.fullmatch(r"S[0-9]{2}[A-Za-z0-9_.-]+", name):
            raise ValueError("invalid script name")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("invalid SHA-256")
    def names(key, field):
        rows = manifest[key]
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) and isinstance(row.get(field), str) and row[field]
            for row in rows
        ):
            raise ValueError(f"invalid {key}")
        return [row[field] for row in rows]

    selected = names("included_scripts", "name")
    excluded = names("excluded_scripts", "name")
    flagged = set(names("forbidden_steps", "script"))
    issues = []
    entries = selected + excluded
    if len(set(entries)) != len(entries):
        issues.append("duplicate or conflicting classifications")
    if set(selected) != set(reviewed):
        issues.append("selection differs from reviewed names")
    if flagged.intersection(selected):
        issues.append("flagged script selected")
    if manifest["unresolved_dependencies"] != []:
        issues.append("unresolved dependencies")
    files = {f.name: f for f in directory.iterdir() if f.name.startswith("S")}
    if set(entries) != files.keys():
        issues.append("manifest does not match directory inventory")
    for name, path in files.items():
        if not stat.S_ISREG(path.lstat().st_mode):
            issues.append("non-regular startup entry")
        elif name in reviewed:
            if hashlib.sha256(path.read_bytes()).hexdigest() != reviewed[name]:
                issues.append("reviewed script changed")
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("directory", "manifest", "reviewed"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    try:
        problems = audit(args.directory, json.loads(args.manifest.read_text()),
                         json.loads(args.reviewed.read_text()))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
    for problem in problems:
        print("BLOCKED", problem)
    if problems:
        raise SystemExit(1)
    print("Selection matches review. Helper behavior and hardware remain unverified.")
