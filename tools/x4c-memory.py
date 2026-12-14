"""Host-only memory correction for the reviewed 64 MiB X4C-WQ loader."""
import hashlib
import sys
from pathlib import Path

EXPECTED = "574969615a5973509bbae98bf95347a5d00e0aac40429dd329031e8f1caf7e4d"


def corrected(source):
    if hashlib.sha256(source).hexdigest() != EXPECTED:
        raise ValueError("unreviewed loader revision")
    text = source.decode("ascii")
    start = text.index("MEM_ALL=")
    end = text.index("MEM_START=")
    # Avoid sed dialect differences when clipping MMZ below reserved memory.
    tail = text[end:].splitlines(keepends=True)
    assert tail[2].startswith("for a in ")
    tail[2] = """for a in $(awk '{for(i=1;i<=NF;i++) if ($i ~ /^(bootcount|ramoops[.]mem_address)=0x[0-9a-fA-F]+$/) {sub(/^[^=]*=0x/,"",$i); print $i}}' /proc/cmdline); do\n"""
    return text[:start] + """# X4C-WQ only. Fail closed on any other kernel memory split.
MEM_ALL=64
MEM_OS=$(awk '{for(i=1;i<=NF;i++) if ($i ~ /^mem=/) print $i}' /proc/cmdline)
[ "$MEM_OS" = mem=34M ] || exit 1
MEM_OS=34
""" + "".join(tail)


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[1:])
    candidate = corrected(src.read_bytes())
    with dst.open("x", encoding="ascii") as output:
        output.write(candidate)
