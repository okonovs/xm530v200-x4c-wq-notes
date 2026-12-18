# X4C-WQ restart and recovery review — 2026-12-18

Baseline [4689506](https://github.com/okonovs/xm530v200-x4c-wq-notes/commit/468950604b53e0a2ebe2ee8cf7b9a8c253d96830).
This review used saved evidence only. No physical trial was performed.

## Restart evidence

All six archived partitions matched the sizes and local SHA-256 values
in the backup manifest. Remote digests were absent. The stock kernel
wrapper and payload CRCs passed. No private partition hashes or data
are published.

Subtracting the observed 45.81 s stock uptime from the host restart
record's modification time places the new boot approximately 63 s after
the timer acknowledgement, 56 s after the service release report and
47.5 s after probe start. These are host observations with network and
filesystem latency, not exact reset timestamps. The 300 s software timer
and 190 s process limit had not expired. Eight samples ended at 40.96 s
without sustained growth in Majestic resident memory. They cannot rule
out a later allocation failure.

The archived watchdog initialization passes 60 to the timeout setter.
Its interrupt handler references kernel_restart. The [stock service
review](x4c-nightly.md#media-release-and-watchdog-2026-12-16) identifies
Sofia as the keepalive source. The timing fits a possible expiry. The saved
IRQ filter omitted IRQ 79, and there is no final kick timestamp, reset
reason, panic trace or power observation. The cleanup read exception hid
the first failure. **Cause unknown.** A process exit alone would not
explain the changed boot ID.

## Bounded diagnostic and recovery plan — awaiting owner approval

- Owner present with independent physical power access. Verify stock
  Ethernet, 1080p RTSP, backup match and RAM staging. Keep the 300 s timer,
  34/30 MiB split and [passed media configuration](x4c-nightly.md#2026-12-18--physical-majestic-rtsp-pass).
  No watchdog adjustments, flash, boot selection or network configuration
  changes on the camera.
- Use one host decoder for 20 s, disconnect for one second, then open a
  fresh connection for 5 s. This shorter first trial checks the recorder
  and reconnect before the previous failure window. It cannot pass the
  endurance requirement. Record each decoded frame's presentation time
  and host monotonic time immediately, plus uptime, IRQ, memory and
  process samples approximately every three seconds. Preserve the first
  error separately before cleanup. Stop on decode error, timing gap,
  loss of management, memory pressure or unexpected reboot.
- Request stock reboot on exit. On lost management alert the owner,
  watch for automatic recovery, and use an independent power cycle if
  needed. Verify changed boot ID, stock services and VI, no open modules,
  matching boot hash, Ethernet and 12 stock 1080p HEVC packets. Close all
  temporary connections and check rollback. Stop on failed recovery.
- Before a longer run review the evidence and reset risk. Require at least
  120 seconds of decoded 720p HEVC near 12 fps, no unexplained gaps or
  decoder errors, a clean reconnect and verified stock recovery.

Offline fault injection against the earlier private recording retained
80 decoded timestamps after a truncated input, 28 on simulated management
failure and at least four across abrupt recorder termination. A cleanup
error did not replace the first error. File replay used assigned 12 fps
timestamps. It is not evidence of live timing or sustained playback.

## Separate QEMU boot result

The pinned nightly kernel and unmodified SquashFS ran under isolated
QEMU 10.2.0 with two CPUs, 64 MiB RAM, a disposable 8 MiB virtual NOR,
synthetic totalmem=64M and no network peer. The 45 s observation ended
during DHCP. A fresh 125 s observation reached login after DHCP timed out.
Linux reported 34 MiB, mounted SquashFS read-only on 31:3 and announced
30 MiB for media. Majestic startup was reported. Both runs ended at their
host time limits. No Ethernet lease, physical sensor, video or bootloader
handoff was demonstrated.

- Firmware [a124104](https://github.com/OpenIPC/firmware/tree/a124104255ea22059694468eca5a9e2261b64c0d), nightly-20261213-a124104
- Local qemu-bench checkout [6338971](https://github.com/OpenIPC/qemu-bench/tree/633897115e5a37e090c8695613fba49ee1f68395), emulator binary identified below

| Artifact | SHA-256 |
| --- | --- |
| Release archive | `1c93493123b93facc334a729e15d03f97ae97ea6b5eff3ba94e16bd301558ef5` |
| uImage | `76eadea006a142b97535d7040d7da2bd5493bf46da589652aabc9ab9e1fe6793` |
| SquashFS | `be5d48a04a4e6a0eadbe51e9c619b3d706bfa3a82fdb31a339801febd39d5e91` |
| Initial virtual NOR | `68c24ad9405dfef2549c620d5298e3ceb1db59736712a2558885445c1818ac0d` |
| Emulator | `92c4ad56f163c9c6e9b31e0a069f553c2f3fc3e1f216b4376e739811644bb269` |

## Physical kernel boot remains unverified

The sole CRC-valid environment found in the aligned scan selected serial
input. Its default boot command did not invoke TFTP. No boot counter or
alternate command was configured. The [kernel audit](x4c-nightly.md#ethernet-first-ram-boot-feasibility)
found no working kexec handoff. The [Coupler workflow](https://github.com/OpenIPC/coupler/blob/fb4eac8f66225caa1a52484a76f6f7affb8b8fa8/.github/workflows/xm.yml)
did not list 000807A8. The [builder list](https://github.com/OpenIPC/builder/blob/53f530530361526eef0eab128bf98f5b39d6d99d/README.md)
lists X4C-WQ-BL with SC2336P, a different sensor.

Missing evidence includes a supported one-time Ethernet entry on this
stock loader, accepted kernel and root handoff with verified RAM ranges,
and an independent reset demonstrated to restore stock even if the new
kernel or NIC is silent. A timer running in stock Linux cannot prove that.
Keep replacement kernels in QEMU until those conditions are met.

## Isolated virtual Ethernet follow-up

Two fresh QEMU runs used the identical release, kernel, SquashFS,
virtual NOR and board emulator hashes above. The only network was a
virtual wire into a restricted user-mode DHCP backend. A separate
QEMU 11.1.4 process provided that backend without a board or guest.
Its SHA-256 was
`79c6851c9c0e8501d95e579f2b690a9c337a48dc215e43693adee04904afd5d0`.
The guest container had no external network. Management was forwarded
only on host loopback.

Both boots mounted the read-only root, obtained an Ethernet lease,
reported Dropbear startup and reached login with 34 MiB Linux and
30 MiB media. The first client check did not confirm a host key.
With a longer handshake window and shorter relay polling interval,
the second client received a server key and reached the unclaimed
device setup message. The guest refused the noninteractive command
with exit 1 as expected from its first-run script. No credentials were
supplied, terms accepted or account configured.

This verifies virtual DHCP and SSH transport to the setup gate. It
does not demonstrate an authenticated management shell, physical
Ethernet under OpenIPC, or a supported stock-to-RAM kernel handoff.

## Physical reconnect diagnostic — 2026-12-18

Baseline `ef2f06e433b3ab18ef6368aa7e3af35373a39bad`. Both RAM trials used
the [same nightly Majestic, CA bundle and settings](x4c-nightly.md#2026-12-18--physical-majestic-rtsp-pass)
on stock Linux with the same 13 open modules, 34/30 MiB split and one
SC223A stream. Firmware and image hashes are listed above. The host
journal stored presentation timestamps and monotonic arrival times for
each decoded frame, with a separate first-error file.

The first run decoded 251 frames and stopped at the rate check before
reconnect. For the second run the host retained that check and reported
its outcome after both connections. The staged payload hashes matched.

| Second run, HEVC 1280×720 | Frames | PTS span | Measured fps | Largest PTS gap |
| --- | ---: | ---: | ---: | ---: |
| Initial client | 251 | 19.9996 s | 12.5003 | 84.18 ms |
| Fresh client | 63 | 4.9578 s | 12.5057 | 82.71 ms |

The second client started 1.26 s after the first exited. Both FFmpeg
processes exited 0 with no decoder errors. Eleven samples showed Majestic
resident memory rising from 4,220 KiB at startup to 4,492 KiB at the end,
peaking at 4,496 KiB. The sampled first CPU count for IRQ 79 stayed zero.
Both stock reboots restored VI and 1080p RTSP with matching boot hashes.

**Reconnect passed. Exact rate failed twice.** Majestic logged 12 fps.
The [SC223A driver](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/sns_sc223a.c#L199-L250)
uses doubled frame length at the 25 fps line timing for its 12 setting,
consistent with 12.5 fps. This source comparison does not establish
the exact code embedded in Majestic. Neither trial crossed the earlier
reset window. Two-minute stability and the cause of the reset remain open.

## Restart timing cross-check against ten stock recoveries

Offline comparison after `a1c43008681cf208f3ce71dc138b777904524788`.
The host wrote the health marker before reading stock uptime and saved
the service list just afterwards. Subtracting the returned uptime from
both file times gives a narrower estimate than using the later restart
summary. Times below assume a stable host clock and unchanged evidence
timestamps. They are estimates of the new kernel's start, not direct
measurements of power loss or the last watchdog refresh.

| Relative to the last pre-cleanup marker | Estimated stock boot |
| --- | --- |
| Ten other capture, Majestic and diagnostic runs | 4.02–4.39 s afterwards |
| Interrupted endurance run | 6.14–6.34 s beforehand |

The interrupted run's new kernel began about 62.4–62.6 s after the
timer acknowledgement, 55.6–55.8 s after service release was reported
and 5.8–6.1 s after the last memory sample. The release helper waits
at least two seconds between requesting Sofia shutdown and reporting
completion. The host cleanup request came too late to explain the reboot.
The 60-second timeout hypothesis remains plausible. Neither a watchdog
expiry nor a kernel fault or power interruption was directly observed.
The short reconnect trial ended before this window. It does not settle
the cause. No new camera run or configuration change was made.

## Host timing rehearsal

Base revision `0479b833919f5f6ffa99344bfdc2388e7cd0277e`. Can the
decoder finish two minutes of media before two minutes have elapsed?
Yes. With FFmpeg 9.1, 1,452 decoded frames covered 120.917 seconds of
assigned timestamps in 0.509 seconds on the host. A 120-second output
limit can also end one frame short of a full 120-second span.

Run `python3 tools/test-stream-duration.py` for the offline cases and
`python3 tools/check-stream-duration.py PRIVATE_EVENTS_JSONL` locally
on a decoder journal. Measure first to last frame on both clocks for
at least 120 seconds, then at least five seconds in a separate decoder.
Keep the existing 12 ± 0.15 fps criterion. A rate mismatch, missing end
record or later cleanup error disqualifies the run. Separately verify
source, codec, dimensions, Ethernet transport and post-reboot stock health.

The private rehearsal repeated a saved raw 720p HEVC clip with assigned
12 fps timestamps. The host recorder SHA-256 was
`ffa614c5a18b2b5ff2b1da040c807a5788776f1c36c51b7123e65d9de663a228`.
An interrupted input retained 80 frames and the first short-stream error
through a subsequent cleanup error. The earlier physical reconnect journal
failed the new duration check as expected. No device contact or image
changes. Reopening a file exercises decoder restart only. Ethernet
endurance and live reconnect after two minutes remain unproven.

With real-time pacing and limits of 125 and six seconds, the checker
accepted 1,500 frames (124.917 s media, 125.676 s host) followed by
72 frames (5.917 s media, 6.673 s host). Both legs measured 12.000 fps.
The private replay script SHA-256 was
`2221e6946a28cd7f0ed7dc79d01c398ac8a7996a0b7121c8575897e4f3c4e7c4`.

## Offline review of bounded watchdog refreshes

Base `815d181856780761bab985532b2200cea815e271`. Could a host request
refreshes only while receiving healthy frames and fresh samples, before
the earlier restart window? In the verified stock module, both open and
release return zero without servicing the timer. The earlier secondary
open/close therefore gives no evidence of a refresh. The cause of the
restart is still unknown.

Run `python3 tools/refresh-review.py PRIVATE_EVENTS_JSONL` on each original
short physical journal. Relative to the recovery arm request, the model
found opportunities at 18.948 and 34.285 seconds on the first run, then
19.676 and 34.959 seconds on the second. Both runs still failed rate.
The model ends at first decoder exit, before reconnect, or at 160 seconds
from arm, whichever comes first. No command is generated or sent.

`python3 tools/test-refresh-review.py` checked a synthetic 180-second
sequence. The final opportunity was at 154 seconds. Interrupt activity,
a backwards uptime jump, low memory, missing RSS, broken timestamps,
a decoder exit, an error, cleanup, lost frames or missing samples all
stopped subsequent opportunities in their respective cases.

Any live implementation still requires owner approval and a check of
freshness at dispatch, including delayed commands, plus a hard deadline
on the camera independent of the client. Keep the 300-second stock Linux
reboot timer separate. If Linux hangs, a physical power cycle may be
needed. No hardware contact, image changes or proof of watchdog expiry.

## Delayed command rehearsal

Base `7335dab5d641bd908192a7cc443ef066402932c0`. The preceding offsets
describe the original 15-second host model. With simulated dispatch
350 ms after sampling, the second recorded run's 15.34 s sample spacing
left only 14.99 s between the previous simulated refresh and the next
observation. The camera-side check correctly refused it. The host now
waits at least 16 s between offers. The helper still requires 15 s from
the previous action to the next observation. With three-second sampling,
the synthetic test now ends offers at 145 s. The two saved journals give
18.948 / 37.350 s and 19.676 / 38.028 s respectively. Reproduce these
offsets with the offline commands above.

The private host rehearsal used the same C timing checks with a simulated
device, clock and filesystem type. Both journals passed with 350 ms of
simulated delay. Stale host samples sent nothing. Delays crossing one
second or the 160-second cutoff were rejected. A lost acknowledgement
stopped dispatch without retry. Lock contention, duplicate starts and
replayed samples were rejected. No hardware was contacted.

Zig 0.14.1 built a static Cortex-A5 helper. The ARM build has no autonomous
loop. It checks the RAM directory, device identity and boot clock before
a single refresh. The clock starts just before the separate 300-second
reboot timer. No timeout change or watchdog disable is requested. Real
clock support, scheduling delays and watchdog response remain unverified.
The proposed 125-second trial and six-second reconnect still need approval.
Stock Linux and media images remain unchanged.

| Private diagnostic component | SHA-256 |
| --- | --- |
| Helper source | `921cc43774945279bad2531e947ec7fbc7f6622d3260a034e29a96ac17c1ebda` |
| ARM build | `005454508a4337057063a6e18d95e40600c4f93a369c1cd1f7aa64c1c1565307` |
| Host dispatch | `ec00cafa4830b638e4f951ba4a8f1abca87f86289e32c96de0023fe84ce04325` |
| Trial module | `05369f6e32ec0a73031f353f0c5cbccf4077822516e5aed461908ffbfca77dbc` |

## Physical Ethernet endurance trial

2026-12-18, base `1e36eca865b4aad71288085df30962acedc8f12f`. One approved
RAM trial on firmware 000807A8, SC223A, 64 MiB, stock Linux 3.10.103.
The [nightly media stack](x4c-nightly.md#2026-12-18--physical-majestic-rtsp-pass)
matched the prior reconnect trial byte for byte in the recorded manifest.
The only added payload was the bounded helper above. No replacement
kernel was booted. The camera used Ethernet and the host used separate
FFmpeg 9.1 HEVC decoders over RTSP/TCP with frame timing preserved.

| 1280×720 | Frames | PTS span | Host span | Measured fps | Max PTS gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial | 1,563 | 124.963 s | 124.459 s | 12.4997 | 84.90 ms |
| Reconnect | 75 | 5.918 s | 5.408 s | 12.5048 | 82.66 ms |

The second client started 1.271 s after the first exited. Both exited 0
with no decoder errors. Maximum host frame interval was 232.02 ms.
Majestic exited 0 after 139.37 s. The first recorded failure was the
12 ± 0.15 fps check on both legs. The overall trial exited 1. Duration,
reconnect and recovery passed. Exact rate and repeatability remain open.

Across 45 samples, peak Majestic RSS was 4,504 KiB and the observed IRQ 79
count stayed zero. Refreshes were acknowledged 56.387, 74.635, 111.267
and 129.678 s after the timer request. The host requested stock reboot at
156.021 s. Surviving the previous restart window is consistent with the
watchdog hypothesis but does not identify the earlier reset cause.

A frame arriving just after the memory record could suppress dispatch.
Replaying the private journal with frames within 2 ms of sampling processed
first reproduced four requests. An offline revision allowing trailing frame
records produced all seven eligible requests without duplicates. Stale
sample, delayed command and lost acknowledgement checks still passed.
The revision has not been run on hardware.

Stock 1920×1080 HEVC returned with 12 packets verified, new boot identity,
stock VI and services, no open media drivers, unchanged launcher metadata
and matching boot partition digest. Both tunnels closed, Safe Mode rollback
was delivered and a fresh check confirmed forwarding off and no listeners.
No flash or environment writes were requested.

| Component | SHA-256 |
| --- | --- |
| Host session | `4a796d460daf52c2fac6412fd1bd65dc3f144a79075c0f9f81045df70530e5b6` |
| Payload and layout hash manifest | `b8778d46866930c0eeef9b8fe423a6a485e6671866710ffe32d16ef920abe350` |
| Majestic settings | `358a7491dec20cfd27263f6225bce654bf06b81012c177f27df59413ee858955` |
| Layout | `9c554b59729cb1e872ecfd1962e24f6572fcf8b4f674d4d8cc5d9971738f6133` |
| Revised dispatch, offline only | `bcd863e5ff8c0a3bfa390cbbd7b418d01be52b89cad469b2e1096d276e2c99c4` |
