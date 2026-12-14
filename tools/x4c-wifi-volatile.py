"""Generate review copies of the pinned X4C-WQ Wi-Fi startup files offline."""
import argparse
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


def generate(root, output):
    root = root.resolve(strict=True)
    if output.resolve().is_relative_to(root):
        raise ValueError("choose a new output directory outside the extracted tree")
    copies = {}
    for name, (original, patched, leaves) in FILES.items():
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"missing or indirect input {name}")
        data = path.read_bytes()
        if sha256(data).hexdigest() != original:
            raise ValueError(f"unexpected nightly file {name}")
        for leaf in leaves:
            data = data.replace(b"/etc/" + leaf, b"/run/x4c/" + leaf)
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
    args = parser.parse_args()
    try:
        generate(args.root, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
