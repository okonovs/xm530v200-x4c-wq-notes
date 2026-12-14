"""Generate review copies of the pinned X4C-WQ Wi-Fi startup files offline."""
import argparse
import runpy
from hashlib import sha256
from pathlib import Path

FILES = {
    "etc/init.d/S40network": (
        "f30de88811a7ad84f030ea8877715824f2f8d3c5c34578b6a31f818be6353eac",
        "80b2f6f46dcab3b4cdc9dbed5728cee72109e9142ead6643aa77a03766e34193",
        (b"wlandev", b"wlan.conf"),
    ),
    "etc/network/interfaces.d/wlan0": (
        "f02e395daf8d7918b56e2d94df38296a4282d27e02256a0a7cf324ce6ac8991b",
        "012796c23a12c6e2a0a5d75d5bcfb73aab5082b2c66ac464a668d1d31ff484fa",
        (b"wlan.conf",),
    ),
}


CRASH = {
    "etc/init.d/S95majestic": (
        "918ae92e7f1eab8592e6fe51893c64dbea5c239e2980f392242a413b2e43822f",
        "5149ecbc653a3bc1615a8e4f210382971aebfe125b5f6323adf133da24364927",
        (b"crash",),
    ),
    "etc/init.d/S98crashlog": (
        "a16b3013477b17d4f4e2e38794b84ad8645377c0c1c4058131815f719aae8c64",
        "122be3a0285d302ef301f47b6d4db6c2e7cbe3f2b47682d88d3f344b1e3556af",
        (b"crash",),
    ),
}


def read_input(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"missing or indirect input {name}")
    return path.read_bytes()


def generate(root, output, bundle=False):
    root = root.resolve(strict=True)
    if output.resolve().is_relative_to(root):
        raise ValueError("choose a new output directory outside the extracted tree")
    copies = {}
    files = FILES
    if bundle:
        files = FILES | CRASH
        name = "usr/bin/load_xiongmai"
        memory = runpy.run_path(str(Path(__file__).resolve().with_name("x4c-memory.py")))
        copies[name] = memory["corrected"](read_input(root, name)).encode("ascii")
    for name, (original, patched, leaves) in files.items():
        data = read_input(root, name)
        if sha256(data).hexdigest() != original:
            raise ValueError(f"unexpected nightly file {name}")
        for leaf in leaves:
            data = data.replace(b"/etc/" + leaf, b"/run/x4c/" + leaf)
        if name == "etc/init.d/S98crashlog":
            # A volatile archive cannot replace the original pstore records.
            delete = b'\trm -f "$PSTORE"/dmesg-* 2>/dev/null\n'
            if data.count(delete) != 2:
                raise ValueError("unexpected pstore cleanup")
            data = data.replace(delete, b"")
        if sha256(data).hexdigest() != patched:
            raise ValueError(f"unexpected edit in {name}")
        copies[name] = data
    output.mkdir(mode=0o700)
    for name, data in copies.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--bundle", action="store_true",
                        help="also stage the memory and crash-log review copies")
    args = parser.parse_args()
    try:
        generate(args.root, args.output, args.bundle)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
