# XM530V200 Lite image check, 2026-12-14

The [OpenIPC nightly](https://github.com/OpenIPC/firmware/releases/tag/nightly)
changes over time. The tested archive was openipc.xm530v200-nor-lite.tgz,
SHA-256 `1c93493123b93facc334a729e15d03f97ae97ea6b5eff3ba94e16bd301558ef5`.
This was a host-only inspection. No image was booted or flashed.

The November image lacked Majestic. The December SquashFS includes Majestic,
S95majestic, open ISP, VPSS and HEVC modules, and an AltoBeam Wi-Fi driver.
The XM530V200 tuning pack matched the host build byte for byte by SHA-256.
These checks do not establish that the camera will join Wi-Fi or stream.

## Memory gate

The observed stock split is 34 MiB for Linux and 30 MiB for MMZ. The stock
boot environment backup has no totalmem entry. If the loader cannot read
that value it defaults to 128 MiB, which would calculate a 94 MiB pool
before reservations. This exceeds the measured board capacity.

The [host tool](../tools/x4c-memory.py) generates a review copy of the exact
loader for this 64 MiB board. It rejects a different loader hash. The copy
requires exactly one mem=34M argument and retains reservation clipping.
Run only the host tool and syntax check below in a fresh directory.

```sh
unsquashfs -cat rootfs.squashfs.xm530v200 usr/bin/load_xiongmai > loader
python3 "$NOTES/tools/x4c-memory.py" loader loader.review
sh -n loader.review
```

Isolated arithmetic tests produced 30 MiB with either command-line order,
29 and 28 MiB for two reservation fixtures and rejection of missing,
duplicate and 35 MiB kernel allocations. The complete loader was never run.

The image init script includes conditional flash erase and writable overlay
paths. A RAM-only boot must exclude those paths and persistent startup writes.
Recovery, Wi-Fi association, management, sustained RTSP and physical HEVC
decode remain unverified under OpenIPC.

## Wi-Fi startup check, 2026-12-14

The stock boot log identifies a USB device with ID `007a:8888`. The nightly
AltoBeam module advertises that exact alias. Run the following on the host
with squashfs-tools installed and the extracted rootfs in the current directory.

```sh
python3 "$NOTES/tools/check-x4c-wifi.py" rootfs.squashfs.xm530v200
```

In this image, S40network selects wireless only with a nonempty `wlandev`
from the boot environment or `/etc/wlandev`. Without it the script tries
Ethernet if present. The verified stock environment backup lacks both
`wlandev` and `wlanssid`. The image has neither `/etc/wlandev` nor
`/etc/wlan.conf`. A RAM-only test therefore needs a way to supply both
the board selection and private network settings before network startup.

The USB script names X2-WQ2 and X6C-WEQ profiles with different power pads.
Neither establishes the X4C-WQ mapping. The stock GPIO number alone does
not identify the corresponding pad. No profile was applied.
