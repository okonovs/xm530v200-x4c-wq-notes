"""Check the reviewed OpenIPC SquashFS offline. No extraction to disk."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOTFS = "be5d48a04a4e6a0eadbe51e9c619b3d706bfa3a82fdb31a339801febd39d5e91"
MODULE = "lib/modules/3.10.103+/extra/hal_apollo/atbm603x_comb_wifi_usb.ko"


def stock_profile(usb):
    selector = b"atbm603x-xm-v200-pad163"
    lines = usb.splitlines()
    matches = [i for i, line in enumerate(lines) if b'"' + selector + b'"' in line]
    if len(matches) != 1 or lines[matches[0] + 1:matches[0] + 2] != [
        b"\txm_v200_wifi 163 atbm603x_comb_wifi_usb"
    ]:
        raise ValueError("unexpected pad 163 profile or driver")
    return selector.decode("ascii")


def inspect(image):
    if hashlib.sha256(image.read_bytes()).hexdigest() != ROOTFS:
        raise ValueError("unreviewed rootfs")

    def read(name):
        return subprocess.check_output(["unsquashfs", "-cat", str(image), name])

    paths = set(subprocess.check_output(
        ["unsquashfs", "-ls", str(image)], text=True).splitlines())
    network = read("etc/init.d/S40network")
    usb = read("etc/wireless/usb")
    module = read(MODULE)
    if b"alias=usb:v007Ap8888d*" not in module:
        raise ValueError("stock USB ID missing from module aliases")
    print("Stock USB ID 007a:8888 matches the AltoBeam driver alias.")
    for name in ("wlandev", "wlan.conf"):
        if ("/etc/" + name).encode() not in network:
            raise ValueError("unexpected network selector")
        print(name, "present" if "squashfs-root/etc/" + name in paths else "absent")
    print("X4C-WQ profile named in USB script:", b"x4c-wq" in usb.lower())
    print("Stock power pad and USB driver match profile", stock_profile(usb))
    print("Static evidence only. Wi-Fi association remains untested.")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]).resolve())
