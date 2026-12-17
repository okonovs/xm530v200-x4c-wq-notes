# X4C-WQ Ethernet installation plan for owner review

**Decision — keep stock flash intact.** The [physical tests](x4c-nightly.md)
prove the OpenIPC media stack works under stock Linux. The OpenIPC
kernel, wired management after boot and independent recovery are unproven.
No installation or boot environment change is authorized by this plan.

## Candidate image and space limits

The six stock backups total 8,192 KiB of NOR. RAM is separate, 64 MiB.

| Stock region | KiB | Proposed treatment if all checks pass |
| --- | ---: | --- |
| Boot | 256 | Preserve bootloader and environment exactly |
| Kernel | 1,536 | Replace only with a verified, accepted kernel image including headers |
| Romfs | 1,280 | First part of a proposed contiguous read-only root |
| User | 4,544 | Remainder of that root, replacing stock userspace |
| Custom | 256 | Preserve |
| Mtd data | 320 | Preserve |

The pinned SquashFS is 4,874,240 bytes (4,760 KiB), 216 KiB too large
for user alone. Romfs and user together provide 5,824 KiB, leaving
1,064 KiB before alignment or image changes. This requires a kernel
that exposes and mounts the combined region despite the existing stock
boot arguments. A single write to either stock partition cannot do this.
The unused space is insufficient for a second stock system. No paired
kernel has been accepted for installation.

## Conditions before an installation decision

1. Recheck all six private backups, hashes, exact device identity, erase
   boundaries and live partition map. Preserve device-specific settings.
   Build a matched Cortex-A5 kernel and read-only root with wired management,
   the working 720p layout, CA bundle and a RAM overlay. Remove automatic
   erase, upgrade and persistent first-boot actions. Review the final
   image sizes including headers and erase-block rounding. Reject any
   overflow, overlapping region or need to change the boot environment.
2. Prove a recovery environment reachable over Ethernet independently of
   the three regions being replaced. Demonstrate a stock restore on
   matching spare hardware, including an interrupted update. Require the
   stock loader to accept the image and a verified fallback on failed
   boot. No such path is known here. The dormant TFTP command is not
   automatic and stock Linux lacks a usable kexec handoff.
3. Before writing, demonstrate the exact candidate from RAM on matching
   hardware with 34 MiB Linux and 30 MiB MMZ. Reject the 128 MiB default.
   Check Ethernet link, management access, sensor detection, stable RTSP
   and restart behavior. Verify that losing the network during the update
   would leave recovery accessible. Obtain separate owner approval for
   the final image hashes, regions and recovery procedure.

## Conditional installation and rollback

Only after those conditions pass, transfer the signed or otherwise
loader-accepted image set over Ethernet into the independent recovery
environment. Verify hashes before erasing anything. With stable power
and all target filesystems unmounted, install and read back the root
segments, then install and read back the kernel. Verify untouched regions.
Use a monitored trial boot with automatic fallback. Accept only after
wired management, memory split and sustained HEVC playback pass.

On any mismatch, failed boot or missed health deadline, return to the
independent recovery system and restore the original romfs, user and
kernel from the verified backups. Check each region before reboot and
verify stock Ethernet and 1080p RTSP. Writing root first still breaks
stock boot if interrupted. Without independent recovery, a failed image
can take Ethernet away permanently. A power cycle repeats the bad boot.
A backup alone cannot restore it. Physical flash programming may be needed.
