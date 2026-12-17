# X4C-WQ boot verification and first physical gate

This rechecks the [cloud NOR milestone](x4c-cloud-boot-20261217.md) on the
X4C-WQ's measured 64 MiB total, 34 MiB Linux/30 MiB video and SC223A at 0x30.
The owner’s two earlier media trials ran under the stock kernel. Their first
frame failure does not show that the OpenIPC kernel cannot boot.

A temporary stock-kernel media trial can help isolate encoder/frame delivery, but it does not exercise the OpenIPC kernel or the bootloader. Keep that experiment separate from the console-only RAM trial and do not do either on a production unit without a separately verified recovery path.

## What was rechecked

1. **Artifact integrity.** Opened both archives independently; verified
   SHA-256, both file sizes, both embedded MD5 records, the ARM/Linux legacy
   uImage header and payload CRCs, 0x80008000 load/entry and valid SquashFS 4.0
   xz superblocks (801 inodes). The two SquashFS files are 4,886,528 bytes; the
   local and published kernels are 1,209,920 and 1,209,832 bytes respectively.
   The 4,772 KiB filesystem fits the generic 5,120 KiB OpenIPC budget, not the
   recorded stock romfs or user partition individually. Checksums check the
   artifacts, not compatibility with the camera's boot policy.
2. **Fresh NOR boots with controls.** Three fresh files, no NIC backend:
   local source-built SC223A, published SC223A and published SC223AP control
   (only the emulated variant register changed). All three serial traces show
   the machine, 34 MiB in Linux, read-only SquashFS on MTD 31:3, 30 MiB
   announced for MMZ, the expected sensor, and an actual login prompt. All
   five host gate tests pass. Neither a boot banner nor a Majestic startup
   message counts as a working stream.
3. **Standalone RAM diagnostic.** The same source-built kernel and the
   published kernel each ran a small, purpose-built ARM PID 1 with no backing
   flash image, no network, no sensor/media startup, and no shell. It mounts
   only proc and waits after printing its result. At `mem=34M`, serial
   shows the kernel unpacked the initramfs and printed `X4C-RAM-OK`. At
   `mem=40M`, it printed `X4C-RAM-REJECT`. That is a deliberate board-policy
   rejection in userspace, **not** a Linux boot failure. The gzip initramfs is
   17,203 bytes. Its legacy ARM/Linux ramdisk wrapper was checked for type
   and identical payload; only the raw initramfs was actually passed to QEMU.

In both QEMU methods the emulator loads the kernel directly. The NOR test
uses an emulator-only flash map and temporary memory environment. QEMU models
a compatible CPU and sensor registers, not the camera PCB, power/reset wiring,
exact timing, genuine video, stock bootloader/DDR bring-up or verification
policy. The RAM diagnostic intentionally does not run OpenIPC's normal
init, services or full filesystem. See
[qemu-bench's Xiongmai boot notes](https://github.com/OpenIPC/qemu-bench/blob/bfe4e0689f4d672d617d33f74b869f01a0be1c24/docs/xiongmai.md#booting-a-flash-dump):
they do not supply a published OpenIPC XM loader for this check.

## How to try it

**Today, offline:** The exact cloud output can be exercised with the NOR
regression kit. On Linux, run `python3 -B test_nor_gates.py -v`, then
`python3 -B test-x4c-nor.py --qemu "$QEMU" --release /path/to/firmware/output/images --local`
with the same [OpenIPC b09a0ab](https://github.com/OpenIPC/firmware/tree/b09a0ab9d691fe3e6c3187911def1031a8e79dcc)
outputs and patched qemu-bench. The kit deliberately pins the exact inputs.
A fresh build of the same commit is comparable, not necessarily
byte-identical. Use its own separately reviewed hash pair. A published
archive is an alternate case, not a substitute for the local bits. No image
or executable is posted.

For the minimal RAM check, build `ram.cpio.gz` from the RAM diagnostic
sources using the XM530 toolchain, then use `test-x4c-ram.py` with that
archive and the verified local `uImage.xm530v200`. The RAM source kit
contains the exact commands and positive/negative output.

**Bench-only physical gate (not available on this X4C-WQ setup):** Verify the board's normal stock boot path before
attempting any temporary boot. The [archived stock review](x4c-nightly.md#stock-boot-selection-and-ram-requirements)
finds serial console selection and a dormant TFTP macro, not a verified
transfer method or initramfs handoff. The stock kernel does not expose
`kexec_load`. Last stock reboot was demonstrated while Linux was still
scheduling; it is not proof of recovery from a hung kernel.

- Capture a **fresh stock UART power-on transcript**, noting the exact unit,
  bootloader/version and reported memory. From a normal owner-authorized
  prompt only, capture built-in help for loading a temporary image into RAM
  and booting a kernel with a ramdisk, if supplied. Redact network details
  and secrets; no flash dump or full environment is needed.
- Proceed only if the stock bootloader demonstrably supports both RAM
  transfer and ramdisk handoff without changing persistent state, meets its
  normal verification requirements, and has a verified independent recovery
  and safe non-overlapping RAM ranges. Generic
  [U-Boot bootm syntax](https://docs.u-boot.org/en/latest/usage/cmd/bootm.html#legacy-boot)
  documents the format, not this particular vendor build. No evidence yet
  supports copying a neighboring board's loader, offsets or recovery.
- If those gates are met, first try only kernel + the console diagnostic in
  a single reversible bench session. Require serial evidence of 34 MiB,
  unpacked initramfs and `X4C-RAM-OK`, followed by restoration of an ordinary
  stock cold boot/stream. Stop on a locked or unsupported console, a rejected
  image, a hang, a missing marker or any need to change persistent state.
  Do not run full OpenIPC RC scripts or use the NOR regression image on the
  camera for this stage. Networking and video would be later tests.

## Current constraint: no UART access

For this camera, UART is unavailable. The [archived stock review](x4c-nightly.md#ethernet-first-ram-boot-feasibility) confirms wired Ethernet management under stock Linux, but it does not identify a configured network bootloader console or automatic TFTP boot. A dormant TFTP macro is not a usable remote selection path. The stock kernel does not implement `kexec_load`. No official supported installation package for this exact device ID was located. The current evidence therefore does not establish a safe remote path to boot the new kernel. Do not select a neighboring model's package or change persistent boot settings to try to work around this.

The remaining no-UART options are to verify an official device-specific update and independent recovery route, or continue targeted RAM-only media work through the existing authorized stock Linux session. The latter can debug frame delivery but cannot establish OpenIPC kernel boot. The observed recovery after a normal stock reboot does not prove recovery if the kernel or Ethernet driver hangs. The QEMU acceptance results above are unchanged.

**Not performed:** No camera or LAN contacted, no bootloader commands or
flash writes on a device, no stock loader validation, no hardware boot or
decoded OpenIPC video.
