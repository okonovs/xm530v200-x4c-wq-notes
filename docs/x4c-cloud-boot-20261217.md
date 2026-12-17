# X4C-WQ · 2026-12-17 · current XM530V200 Lite baseline

**Question:** Can the current upstream kernel and filesystem underpin an offline
boot test with the X4C-WQ's measured memory split, without writing camera storage?

This is a continuation of [the 17 December hardware notes](https://github.com/okonovs/xm530v200-x4c-wq-notes/blob/766306ba9e0dbd4d669ed8809fa1c74e3bade3ea/docs/x4c-nightly.md).
The earlier RAM-only trials loaded OpenIPC media modules on the **stock kernel**.
Encoder creation succeeded in the second trial, but the first frame request
returned errno 512. No OpenIPC kernel boot or decoded camera frames were established.

## Results from the cloud build

- [OpenIPC/firmware at b09a0ab](https://github.com/OpenIPC/firmware/tree/b09a0ab9d691fe3e6c3187911def1031a8e79dcc):
  `make BOARD=xm530v200_lite` generated the Buildroot configuration. The first checks used upstream's published binaries. A clean local build was subsequently completed and boot-tested, as recorded below.
- Independently cross-compiled [openxiongmai 76bfc5b6](https://github.com/OpenIPC/openxiongmai/tree/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34)
  with the OpenIPC XM530 toolchain, Cortex-A5, soft-float, Thumb. Built
  `libxmv200.a` and static ARM EABI5 `xmv200-test`. The host-generated XM530V200
  table (68 tunings, 2,633,424 bytes) **matches the release byte for byte**
  by SHA-256. No capture code was run.
- Both the `latest` and `nightly` copies of `openipc.xm530v200-nor-lite.tgz`
  were identical. Their two internal MD5 checks passed. The rootfs identifies
  itself as `nightly-20261216-b09a0ab`. The rolling tags may change.
- [Builder at 36d9c7e](https://github.com/OpenIPC/builder/tree/36d9c7ee0756a15931eb5de9425c03024de40160/devices)
  contains 14 XM530V200 profiles, none for X4C-WQ. X4-WQ2 and X6C-WEQ
  are not substitutes.

| Evidence | Implication |
| --- | --- |
| [Physical readback](x4c-wq-readback.md): SC223A, 1920×1080; 64 MiB total, 34 MiB Linux / 30 MiB video | Do not use the emulator's 128 MiB default. The release loader still falls back to 128 MiB if total memory is absent; the archived stock environment lacked that setting. |
| [Archived geometry](firmware-analysis-2026-11-12.md): 8 MiB total; 1,536 KiB kernel, 1,280 KiB romfs and 4,544 KiB user | The 1,209,832-byte kernel fits the recorded kernel space. The 4,886,528-byte SquashFS (4,772 KiB) exceeds either filesystem partition alone. The stock layout is not a drop-in match. |
| [USB evidence](x4c-nightly.md): ID `007a:8888`, power pad 163 | Rechecked the release: the AltoBeam driver has the matching alias and `atbm603x-xm-v200-pad163` calls the pad-163 helper. No Wi-Fi association was tested. |
| [Kernel config](https://github.com/OpenIPC/firmware/blob/b09a0ab9d691fe3e6c3187911def1031a8e79dcc/br-ext-chip-xiongmai/board/xm530/xm530v200.generic.config): MMC block and SquashFS built in, `CONFIG_MMC_XM_V200_SD=m` | `xm_v200_sd.ko` is inside the release filesystem. An SD root therefore needs the slot driver **before** mounting that filesystem, for example in an initramfs. The recorded stock boot selects flash. Card storage does not establish SD autoboot. |

The prior Wi-Fi checker correctly rejects this new rootfs as unreviewed;
the loader hash also differs from the earlier memory tool's pin. Neither
guard was relaxed. The Wi-Fi comparison above is an independent static check.

## Upstream hardware progress

[OpenIPC firmware issue #3204](https://github.com/OpenIPC/firmware/issues/3204) records a December 15 maintainer report that the December 13 nightly delivered H.265 over RTSP on a different physical XM530V200 camera. This is hardware evidence for the SoC, not confirmation for this exact board or sensor.

## Reproduction and immutable evidence

Run from the matching source directories. These are host-only checks.

```sh
# Inside openxiongmai, with the XM530 compiler on PATH:
make -C tools/xmv200-test CROSS_COMPILE=arm-openipc-linux-musleabi- \
    CFLAGS="-Os -mcpu=cortex-a5 -mfloat-abi=soft -mthumb"
make -C tools/xmv200-tunings HOSTCC=cc out/xm530v200.bin
sha256sum tools/xmv200-tunings/out/xm530v200.bin
# Inside an empty directory containing the pinned published archive:
sha256sum openipc.xm530v200-nor-lite.tgz
tar xf openipc.xm530v200-nor-lite.tgz
md5sum -c ./*.md5sum
sha256sum uImage.xm530v200 rootfs.squashfs.xm530v200
unsquashfs -cat rootfs.squashfs.xm530v200 usr/lib/os-release
unsquashfs -cat rootfs.squashfs.xm530v200 usr/share/xmv200/xm530v200.bin | sha256sum
```

| Input or output | SHA-256 |
| --- | --- |
| Published archive | `7c9d07f6aad9babac55fa82b485690e34f2ce1bbda36db99166a90c5cad8e7eb` |
| uImage | `f6d3bc52989b0c2a0773cb720bcb187cdbda23495d16f5eabd5032bd336498b6` |
| SquashFS | `0b0092afd66afd3074a087cc9a0304963f7777569d268bd95952ecf7ac4674fa` |
| XM530 toolchain archive | `c88003c5beb4eb9090a1cc03a02439888c25578bfa58924b21ef28a2762b94eb` |
| Both tuning tables | `9492b1987bf0c5b2903b75d5358e498b0b4cbd158c1ac9794502571fc102e5e2` |

## Internal-flash baseline in QEMU

The December 16 upstream image reached `openipc-xm530v200 login:` in QEMU 10.2.0 with [qemu-bench bfe4e068](https://github.com/OpenIPC/qemu-bench/tree/bfe4e0689f4d672d617d33f74b869f01a0be1c24). QEMU loaded the kernel directly. The unmodified SquashFS mounted read-only from a disposable 8 MiB emulated NOR using the OpenIPC test layout, not the stock partition map. Linux reported 34 MiB and the loader selected 30 MiB for video. Temporary emulator environment data supplied `totalmem=64M`; the camera’s saved environment was not used.

With one sensor configured to the board’s measured ID, the guest initially reported SC223AP because QEMU did not model SmartSens variant register `0x801b`. An emulator-only change made the register configurable while keeping the old default. With the [recorded board readback](x4c-wq-readback.md) value of zero, the unchanged guest reported one **SC223A**, `Starting majestic: OK`, and the OpenIPC login prompt. This confirms startup in the emulator, not a decoded stream. Emulated clock, DMA and missing exFAT warnings remain.

### Source-built artifacts also boot

A clean cloud build of the same upstream revision completed with `make BOARD=xm530v200_lite` (exit 0; 11m19s, no firmware-source edits). The **locally built kernel and locally built filesystem** passed the same isolated QEMU boot: one emulated SC223A, 34 MiB for Linux and 30 MiB for video, and an OpenIPC login prompt. The release image also passed, with separate SC223A and SC223AP discriminator controls. Five host-side gate tests passed. No decoded H.265 stream, stock-layout compatibility, or physical boot is claimed.

| Local artifact | Size | SHA-256 |
| --- | ---: | --- |
| Firmware archive | | `f6e2c1671b23434457b296123cc77e590007840e9fb7440823eb2f3af2deb549` |
| uImage | 1,209,920 B | `70c77a002acf9253e3906e55ae7ed01799078a17e4d5ac948624c64e968dc45a` |
| SquashFS | 4,886,528 B | `d64b9de1fea4923c4c7f58be9b6ae6673f2ebaa83998af3d0f8b0e2d6d5db974` |

**Next gate:** Validate a reproducible X4C-WQ internal-flash boot configuration, then verify a recoverable physical boot through a supported method. The SD route is not being pursued. No production image is established.

No camera or LAN contact, device writes, bootloader changes or physical
boot were part of this run. No device dumps, binaries or credentials are included.


[Independent recheck and first physical test gate](x4c-boot-methodology-20261217.md).
