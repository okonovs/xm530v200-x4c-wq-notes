"""Summarize a sanitized /proc/modules snapshot from stdin. Python 3.9+."""
from graphlib import TopologicalSorter
import json
import re
import sys


def analyze(data):
    rows, media = data["rows"], data["media"]
    if not isinstance(rows, list) or not isinstance(media, list) or not media:
        raise ValueError("Expected rows and a nonempty media list")
    if len(set(media)) != len(media):
        raise ValueError("Repeated media module")

    graph = {}
    residual = {}
    for row in rows:
        if not isinstance(row, str) or len(row.splitlines()) != 1:
            raise ValueError("Expected one module per row")
        name, size, refs, holders, state = row.split()
        if name in graph or not re.fullmatch(r"[a-zA-Z0-9_]+", name):
            raise ValueError("Duplicate or invalid module")
        if state != "Live" or not re.fullmatch(r"[0-9]+", size) or not int(size):
            raise ValueError("Invalid state or size")
        if not re.fullmatch(r"[0-9]+", refs):
            raise ValueError("Invalid reference count")
        if holders != "-" and not re.fullmatch(r"(?:[a-zA-Z0-9_]+,)+", holders):
            raise ValueError("Invalid holder list")
        users = [] if holders == "-" else holders[:-1].split(",")
        if len(set(users)) != len(users) or len(users) > int(refs):
            raise ValueError("Inconsistent holder count")
        graph[name] = set(users)
        residual[name] = int(refs) - len(users)

    if not set(media) <= graph.keys() or any(not h <= graph.keys() for h in graph.values()):
        raise ValueError("Missing module")
    TopologicalSorter(graph).prepare()  # Reject cycles, including self references.
    selected = set(media)
    return {
        "residual": {m: residual[m] for m in media},
        "external": {m: sorted(graph[m] - selected) for m in media},
    }


if __name__ == "__main__":
    try:
        print(json.dumps(analyze(json.load(sys.stdin))))
    except (ValueError, KeyError, TypeError) as error:
        sys.exit(f"Invalid snapshot ({type(error).__name__})")
