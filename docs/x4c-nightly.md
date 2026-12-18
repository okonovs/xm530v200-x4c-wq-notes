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
`/etc/wlan.conf`. The X4C-WQ test camera uses
**Ethernet**. The saved stock sample shows eth0 up. The nightly includes
an eth0 DHCP configuration, ifup, udhcpc and get_mac. With no wireless
selector, S40network calls ifup eth0 if that interface exists. A wired
trial needs no Wi-Fi profile or credentials. Ethernet link, DHCP and
management access under OpenIPC remain untested.

The stock wireless daemon still matters for media ownership. Its archived
eth0 lookup calls read the host IP, gateway and MAC. These calls alone
do not establish ownership of Ethernet configuration or DHCP renewal.

The USB script names X2-WQ2 and X6C-WEQ profiles with different power pads.
Neither establishes the X4C-WQ mapping. The stock GPIO number alone does
not identify the corresponding pad. No profile was applied.

## RAM startup review

The host review found four conditions that matter for a temporary boot.

- S30customizer can invoke wireless and pin configuration helpers and create
  marker files under /etc. Skipping S40network alone leaves another path
  to hardware setup. The proposed startup list still includes S30customizer
  and cannot be treated as safe for RAM testing.
- In S40network a MAC override is optional. After a successful wireless
  helper, the absence of both an SSID and a nonempty wireless configuration
  causes the script to try Ethernet if present.
- S95majestic counts crashes strictly less than 600 seconds old. At five
  crashes it attempts to record a loop under /etc/crash. A host simulation
  incorrectly counted an event exactly 600 seconds old when later crashes
  were closer together. This can falsely predict that the service stops.
- When the boot counter helper is available, S99bootok counts a check as
  good if Majestic is absent or non-executable, or if its process exists.
  Eight consecutive good checks trigger an attempt to clear the counter.
  A RAM test must exclude this action. The checks cannot establish RTSP
  availability or sensor output.

These findings come from the nightly startup text and host tests. Physical
OpenIPC boot and streaming remain unverified.

The [corrected crash model](../tools/check-majestic-window.py) now drops
expired events on every crash. Run `python3 tools/check-majestic-window.py`
for 626 timing checks, including the exact 600-second boundary. This models
restart delays without an upgrade lock. It does not start Majestic.

## Additional startup checks

The host manifest now excludes S30customizer. Four more paths need
attention before a temporary boot. These are potential effects in the
nightly scripts. The backing filesystem determines whether writes persist.

| Script | Effect to account for |
| --- | --- |
| S02fakehwclock | Calls the clock helper with `save` on stop. Checking only start misses this path. |
| S31hostname | Can update the hostname, hosts file and automatic naming marker under `/etc`. |
| S49ntpd | If the live configuration is missing and a ROM copy exists, it attempts to restore `/etc/ntp.conf`. |
| S99rc.local | Delegates to local scripts whose effects need separate review. |

S36zram targets the compressed RAM device. Its presence does not establish
that the board has enough free memory or that the module loads.

The candidate manifest still fails a negative control. A synthetic new
startup entry that creates a marker under `/etc` was flagged by the scanner
and still included in the list. An unfamiliar entry or an unresolved helper
must block acceptance until reviewed. No startup script was executed.

## Checking a proposed startup selection

Run `python3 tools/test-startup-selection.py` for the offline regression
tests. The independent checker rejected the previous candidate because of
unresolved dependencies. Adding the synthetic marker script also triggered
both a selection mismatch and a flagged entry.

Use `python3 tools/check-startup-selection.py INIT_DIR MANIFEST REVIEWED`
with an extracted init.d directory and two JSON files. MANIFEST lists
`included_scripts` and `excluded_scripts` as objects with a `name` field,
`forbidden_steps` as objects with a `script` field, and
`unresolved_dependencies` as an array. REVIEWED maps each separately
reviewed, selected script name to its lowercase SHA-256 digest. Keep that
map independent of the candidate. Generating it from the candidate during
validation defeats the check.

This is a consistency check only. It cannot certify the manifest's claims
about helper programs or storage. The nightly rcS enumerates scripts itself
and does not consult the JSON. No boot path was changed.

## Selection regression follow-up

Three subsequent offline revisions rejected the unknown marker fixture.
All three still selected a copy of S01printktime whose contents were
replaced with a simulated write to an unrelated file under /etc. The
separate digest check above remains necessary. The nine selected names
were identical across all three revisions, with Majestic and networking
already excluded in the first. This selection cannot provide live RTSP.

The last revision put rcS in the excluded list. That conflicts with the
checker's S-prefixed inventory. Review rcS separately as the launcher.
Changing its classification has no effect on what the image executes.
No target scripts were run.

## Volatile Wi-Fi inputs for offline review

With Python 3.9 or later, run the following against an extracted copy of
the pinned nightly. Use a new output directory outside the extracted tree.

```sh
python3 tools/x4c-wifi-volatile.py extracted-root review-output
```

The two review copies preserve environment precedence. S40network reads
the fallback device selector from `/run/x4c/wlandev`. Both its fallback
configuration check and the wlan0 pre-up reader use `/run/x4c/wlan.conf`.
Replaying the patch against freshly extracted files reproduced both output
hashes. The generator checks input and output hashes and never executes
the scripts. The copies are for review only.

The image declares /run as tmpfs. Actual use would require verifying the
mount and provisioning both inputs privately before network startup.
This change supplies neither settings nor a power-pad assignment.
USB binding, association and remote access remain unverified.

## Combined offline review

Use `python3 tools/x4c-wifi-volatile.py --bundle extracted-root review-output`
to generate five non-executable review copies from the same pinned image.
The tool combines the two wireless edits, the 64 MiB loader correction
and two startup edits. It validates all five inputs before creating output.

S95majestic and S98crashlog share `/run/x4c/crash`. The latter retains
the original pstore records on both the duplicate and new archive paths.
A copy held in RAM can disappear on reboot. Retained records can recur,
and archive size must fit the available RAM.

These files alone cannot boot a camera. They leave the image's init,
overlay mounts and boot counter logic untouched. Mount verification,
private runtime directory creation, watchdog behavior and physical
recovery remain separate prerequisites. No target code was executed.

## X4C-WQ Wi-Fi power profile, 2026-12-16

The running stock module reports 163 in its Wi-Fi power parameter.
The boot log independently names 163 and the attached USB device reports
`007a:8888`. Both copies of the power module in the verified backup
match byte for byte. Its initialization routine uses the positive parameter
as a pad index with the same base and four-byte stride as the nightly USB
helper. The stock cold-start branch and the helper select the same two
output states in order with two-second delays.

This resolves the earlier pad question. The pinned image already has a
matching selector, **`atbm603x-xm-v200-pad163`**. The offline Wi-Fi
checker above verifies its driver and pad against the pinned image.
The stock driver can skip the initial transition depending on the current
state. The nightly helper always cycles it. No profile was run on hardware.
OpenIPC association, interface naming and recovery still require testing.

## Stock kernel compatibility, 2026-12-16

The pinned nightly passes the offline symbol check against the backed-up
X4C-WQ kernel. **The running stock media stack conflicts with the open
drivers.** No module was loaded on the camera during this check.

Run the [checker](../tools/check-x4c-kernel.py) locally with Python 3,
pyelftools and unsquashfs. Keep the two input files private.

```sh
python3 tools/check-x4c-kernel.py mtd1.bin rootfs.squashfs.xm530v200
```

The check validates the uImage header and payload CRCs, decompresses the
kernel, and compares two sorted export tables with their string pool.
It found 4,482 kernel exports. The nightly set covers 24 open drivers
referenced by load_xiongmai, the SD and AltoBeam USB modules and their
cfg80211 dependency. This includes conditional peripherals. All 405
distinct strong imports resolve by name, 348 in the kernel and 57 via
modules.dep dependencies. The printed order is a dependency traversal,
not a hardware startup sequence.

The modules match the archived stock ARM EABI5 format, 284-byte module
descriptor size and 3.10.103+ SMP mod_unload ARMv7 p2v8 version tag.
There are no symbol version CRCs to verify interface types. The online
VPSS lookup has an open_isp provider for vpss_isp_online. Static imports
cannot establish all dynamic lookups, hardware timing or runtime safety.

A separate comparison matched the 28 names from the saved running module
list to archived stock files. Seven open drivers overlap 18 stock exports.

| Open driver | Stock provider | Shared names |
| --- | --- | ---: |
| open_acodec | acodec | 1 |
| open_isp | isp | 4 |
| open_mmz | mmz | 3 |
| open_rgn | rgn | 1 |
| open_vb | vb | 5 |
| open_vo | vo | 2 |
| open_vpss | vi | 2 |

This excludes cfg80211, already present under the same name. The stock
Wi-Fi and watchdog drivers have no strong import dependency on the stock
media modules. That separation does not extend to userspace. Sofia holds
both the watchdog and media devices. In archived xm_wdt.ko the registered
open and release callbacks simply return zero. Closing the descriptor
cannot be relied on to stop the timer. The stock launcher also writes
persistent files after Sofia returns.

The [reviewed layout startup](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/board.c#L1184-L1192)
resets shared media memory and the encoder. A separate stream number
does not isolate that startup. No supported way to keep Sofia running
while starting this stack has been established.

## Media release and watchdog, 2026-12-16

The archived Sofia and libdvr.so match the stock backup byte for byte.
ARM call analysis found a watchdog creation call and a callback that calls
WatchdogWrite. REA and the library instructions agree that the active
write path uses a keepalive request. The creation path requests a timeout
value of 60. The callback's four-byte argument containing 40 does not
set that timeout. The actual live interval and time remaining are unknown.

The channel stop routine indexes per-channel and per-stream state and
has an indirect dispatch. A distinct system exit routine directly calls
VPSS exit and VENC exit. No direct ARM branch to that system exit routine
was found in the executable text. Indirect calls remain possible. There
is no verified handoff that releases all devices and preserves watchdog
service while leaving the launcher blocked.

All eleven archived modules below register cleanup callbacks. Across
eight saved snapshots of 28 modules each, the reference counts left
after subtracting listed module holders were consistent.

| Stock modules | Remaining references per module |
| --- | ---: |
| mmz | 3 |
| vi | 2 |
| vb, sys, vo, isp, rgn, venc, hevc, jpeg, i2c | 1 |

No listed holder of these modules fell outside this set. The 14 remaining
references cannot be attributed to individual processes from module counts.
A separate descriptor sample shows Sofia, isp and wlandaemon each holding
VI and MMZ. Descriptors may be shared. Stopping a stream alone is
insufficient evidence that the drivers can be removed.

The [offline checker](../tools/check-x4c-refs.py) accepts JSON on stdin
with the first five fields of each saved /proc/modules row and the names
to inspect. Include every row and omit kernel addresses. For example,

```sh
echo '{"rows":["vi 100 2 rgn, Live","rgn 100 0 - Live"],"media":["vi"]}' | python3 tools/check-x4c-refs.py
```

This synthetic case reports one residual reference and one external
holder (rgn). Zero residual references alone cannot establish safe removal.

### What a successful channel stop actually means

The archived Sofia ARM instructions resolve the channel-stop dispatch
through the channel object's method table and the default encoder table.
The first method removes a matching active callback. Reaching the lower
stop routine depends on a separate feature check, the remaining callback
count reaching zero and the stream's active bit being set.

For an active normal stream, the lower CaptureStop routine calls
XM_MPI_VENC_StopRecvPic. **Even when that call fails**, CaptureStop
can print the failure, clear its stream flag, print success and return
zero. REA/Ghidra and the ARM branch trace agree on this fallthrough.
Neither that return code nor the final log line establishes that the
encoder stopped or that VI and MMZ are free.

The archived wireless daemon stores VI and MMZ descriptors in separate
process-wide slots initialized to -1. Its frame and mapping paths reuse
those descriptors. The examined media wrappers have no direct branch
to the imported close function. This does not exclude indirect cleanup
or cleanup elsewhere. The saved live descriptor sample independently
shows both devices open in the wireless daemon.

A future handoff must independently check device ownership and module
references after any proposed release. There is still no verified path
to release both handles while the wireless daemon continues running.
No service was stopped for this analysis.

## Ethernet-first RAM boot feasibility

The local OpenIPC XM530V200 generic kernel configuration selects
`CONFIG_XMMAC_ETH=y`, and the build log shows the xmmac driver compiling.
The stock boot log identifies xmmaceth. The wired driver is built into
this OpenIPC configuration. Physical link and DHCP remain untested.

The backed-up stock kernel lacks a working `kexec_load`. Offline inspection
matched two ARM system-call tables against all 35 unimplemented slots
in the first 380 entries of the local Linux 3.10 ARM calls.S reference.
In both tables entry 347 points to the same stub as those slots. Its ARM
return value is -38 (ENOSYS). The adjacent entries use different handlers.
This rules out a standard kexec handoff from this stock Linux image.

A separate boot path and independent recovery are still required. A
minimal RAM filesystem would need its own init, Ethernet configuration
and management service before any media drivers start. The normal
firmware startup scripts have not been cleared for this purpose.

### Stock boot selection and RAM requirements

The stock boot partition contains multiple copies of environment text.
Only one candidate passed the CRC check for a 4 KiB aligned environment
of 4, 8, 16, 32 or 64 KiB. That 64 KiB copy selects serial for all three
console streams and a one-second boot delay. The default command reads
the stock kernel partition from flash and boots it. The ARM autoboot
routine reads the delay and command, polls console input, and passes the
selected command to the interpreter on timeout.

A separate TFTP kernel boot macro exists, but the default command does
not call it. No configured network console, automatic TFTP boot or
boot-count fallback was identified. A TFTP client alone does not provide
a way to select a temporary kernel from Ethernet. This assessment applies
to the archived settings. No live bootloader command was issued.

Two private file sets were assembled offline from the pinned nightly.
The table counts regular file bytes once, excluding archive overhead.

| Contents | Files | Bytes |
| --- | ---: | ---: |
| BusyBox, Dropbear and musl | 3 | 1,252,476 |
| Above plus Majestic, shared libraries and XM530V200 tuning | 17 | 6,954,580 |

For each executable the ARM ELF interpreter resolves within the set
and all strong dynamic imports have a matching exported name in its
dependency tree. This check excludes runtime plugin loading, hardware
access and actual execution. Neither set contains startup scripts, keys
or a complete bootable root filesystem.

Three saved stock samples reported 1,260 to 1,864 KiB of MemFree.
Reclaimable memory and actual peak use remain unknown. Staging the full
set alongside the stock application has no verified memory margin.

### Physical RAM-only userspace check, 2026-12-16

The pinned nightly's BusyBox and musl ran together on the physical
X4C-WQ under the stock kernel. Both executables were copied into a fresh
private directory on verified writable ramfs and read back byte for byte
before execution. Invoking BusyBox through the staged musl loader returned
`3.10.103+ armv7l` with exit status zero. The process map showed both
files coming from RAM. The staged BusyBox also read eth0 as up.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| BusyBox | 555656 | `2903d0cccb226844a422824830a213396d6f36de05daf8ab43d322c530f7368a` |
| musl | 526032 | `0adab3c690472ac86af1313301cc16c6707dceccfc5f634406af97c41c54def2` |

MemFree was 1,276 KiB before staging, 1,024 KiB after both copies and
1,012 KiB after the commands exited. These samples do not measure peak
usage. The stock reboot restored network access. Host ffprobe received
12 stock HEVC packets at 1920×1080.

Separately, host-built XZ SquashFS images with 64 KiB blocks reduced
the basic set to 770,048 bytes and the media set to 2,527,232 bytes.
All regular files matched the inputs after decompression. No image was
mounted on the camera. No OpenIPC kernel, service, media driver or video
pipeline was started in this test.

## Physical Majestic dependency check, 2026-12-16

On the stock kernel, all 15 files staged in RAM matched their host
SHA-256 hashes after readback (4,150,368 bytes total). The nightly
musl 1.2.4 loader first listed BusyBox dependencies as a control.
Its list-only check of Majestic then exited 0 with all 13 dependencies
resolved, including the loader itself. Majestic SHA-256 was
`85c31f95a181bf15c1a7af848bf726b737e8aab78bd0c09560108eebe76ce9a2`.

The lowest sampled MemFree was 876 KiB. Startup memory remains unknown.
The test did not enter Majestic, initialize the sensor or produce OpenIPC
video. After reboot, the automated check lost contact before verifying
stock RTSP. The owner independently confirmed normal boot and live
stock video at the recorder.

## Stock launcher and shutdown, 2026-12-16

The archived launcher matches the script read from the camera byte
for byte. A saved process tree places the shell running that script
between the supervisor and Sofia. The script runs Sofia in the foreground
and then writes four files on the writable JFFS2 partition. The supervisor
opens a log under /var, which was RAM-backed in the live mount table.
The persistent copy happens in the shell after the application returns.
A normal application exit is therefore unsuitable for a RAM-only trial.

The archived init table runs the boot script once and has no Sofia
respawn entry. It requests an unmount on shutdown. The matching BusyBox
init shutdown path runs shutdown actions before sending TERM, syncing,
sending KILL and syncing again. This ordering alone cannot guarantee
that the unmount succeeds or that the shell stays inactive.

The boot script also has a destructive recovery branch on failure to
mount the writable partition. Neither of the two saved kernel logs
showed an erase or JFFS2 error. Those logs cannot exclude userspace
actions. Do not replay the stock startup scripts for an OpenIPC trial.

In the archived watchdog module the successful initialization path
requests IRQ 79, starts the watchdog and sets a timeout argument of 60.
The interrupt handler contains a kernel restart call. The actual live
countdown and reliable recovery from a driver hang remain unverified.

### Live ownership before releasing any devices

The camera reported stock VI on IRQ 68 and the watchdog on IRQ 79.
The watchdog interrupt counts were zero on both CPUs. A separate audio
process was attached to one Sofia thread. No audio was accessed.

The first sample used an unavailable readlink command. Its descriptor
counts are invalid. A second session used filtered directory listings
and found the same process relationships and selected device counts in
two snapshots of eight processes.

| Process | Selected open devices | Flash-backed descriptors |
| --- | --- | ---: |
| Supervisor | RAM log | 1 |
| Launcher shell | None observed | 1 |
| Sofia | H.265, MMZ, RGN, SYS, VB, VENC, VI, watchdog | 2 |
| ISP process | H.265, ISP, MMZ twice, RGN, VB, VI | 2 |
| Wireless daemon | MMZ, VI | 0 |

The other three sampled processes had no matching descriptors. The six
matches count descriptors, which may be inherited or shared. Access modes
and actual writes are unknown. Stopping only the launcher cannot establish
that Sofia and the ISP process have no writable files on flash.

Neither session stopped a service or changed a module. After each stock
reboot request the host verified 12 HEVC packets at 1920×1080 at the
19-second recovery check. This was the stock stream.

## Physical CPU target and file access, 2026-12-16

Both CPUs reported ARM implementer 0x41 and part 0xc05
([Cortex-A5](https://github.com/torvalds/linux/blob/master/arch/arm/include/asm/cputype.h)).
The feature list lacks idiva and idivt. The Cortex-A7 build of a
read-only process metadata reader stopped with an illegal instruction
(exit 132). Rebuilding the same source with Zig targeting
`arm-linux-musleabi -mcpu=cortex_a5` ran successfully from verified RAM.
The A7 binary contained integer division instructions. The faulting
instruction was not recorded.

Rebuild the library and application together. The guarded private
capture build now targets Cortex-A5 throughout. Its SHA-256 is
`29bb3599effdc9c4515d9ad0da3750e8e8f8c2d9fb27b43f1e79a62fb52dc08f`.
It has not run on the camera. The [local build check](../tools/check-x4c-cpu.py)
requires pyelftools and checks ELF tags only. It rejected both old A7
executables and accepted both A5 rebuilds. The nightly Majestic and 13
libraries identify generic ARMv7-A, outside this local build check.

Two identical snapshots covered 49 processes each with zero reported
scan errors. The earlier six handles were raw MTD device descriptors.
The wider scan found a seventh in another process. All seven had
read/write access, the same device node inode and unchanged file
positions. No descriptors or mapped files on the mounted writable
JFFS2 filesystem appeared in either snapshot. These observations cannot
establish shared file descriptions, exclude transient writes or protect
against new opens by the launcher. No flash device was opened by the reader.

Only Sofia held the observed watchdog descriptor. Sofia and the ISP
process both held the JPEG device in addition to the video devices
reported earlier. After each session stock RTSP returned 12 HEVC packets
at 1920×1080 at the 19-second check. No media driver was switched.

## Live launcher hold and memory detection, 2026-12-16

A Cortex-A5 RAM helper ran the upstream layout parser and memory query
on the camera. The 12 fps layout parsed, the stock stack failed the open
module check as expected, and **xmv200_ram_mb returned 0** (unknown).
The [upstream query](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/sys.c#L165-L190)
reads mmz_start and mmz_size through sysfs. In the archived vendor module
both parameters have mode 0000. In the pinned nightly open_mmz module
both have mode 0444. Verify the live value before starting the open
pipeline. Do not substitute 64 for an unknown result.

The [standalone preflight](../tools/check-x4c-preflight.c) isolates these
checks from the private launcher trial. It was cross-compiled offline.
For the pinned SDK, build with an ARM Zig toolchain as follows.

```sh
lib="$SDK/libraries/libxmv200"
zig cc -target arm-linux-musleabi -mcpu=cortex_a5 -O2 -static \
  -ffunction-sections -Wl,--gc-sections -I"$lib" tools/check-x4c-preflight.c \
  "$lib/sys.c" "$lib/layout.c" -o check-preflight
```

The trial paused only the waiting launcher shell. Its stopped state
was observed in 30 successive checks. The main stock encoder sequence
advanced from 3082 to 3106 during the hold and to 3117 after resumption.
The launcher resumed and the independent timer check passed. The host
parser rejected an underscore in the saved result, so the additional
RTSP packet count during the trial is unavailable. The saved result
was verified offline. After reboot, ffprobe verified 12 stock HEVC
packets at 1920×1080 at the 19-second check.

Sofia held the watchdog before the pause and stayed running. A hold
alone does not demonstrate safe service exit or driver replacement.
No OpenIPC stream was produced.

## Independent recovery on the stock kernel, 2026-12-16

A verified RAM-only helper opened the stock watchdog read-only while
Sofia was running and closed it successfully. It sent no watchdog
requests. The observed device was a character device with major 10 and
minor 130. The archived driver open and release callbacks both return
zero. A second open does not prove a keepalive handoff.

The helper started a one-shot 15-second monotonic timer. Before closing
the command socket, the host verified that the timer was parented to
PID 1 and held only three descriptors, all pointing to /dev/null. The
timer used the normal stock reboot command. The Mac issued no reboot
command after arming. The last stock packet report arrived 15.38 seconds
after the host began the trial.

The boot ID changed and uptime decreased from 277.82 to 17.78 seconds.
Host ffprobe received 12 stock HEVC packets at 1920×1080. The management
connection could be opened again. This demonstrates recovery without
the original command socket while Linux is scheduling normally. It
does not establish recovery from a kernel hang or a broken Ethernet driver.

Two saved Sofia status samples show SIGTERM caught. The archived
executable registers a handler for SIGINT and SIGTERM that conditionally
prints a message and calls exit(0). Its finalizer array has 31 entries.
The immediate handler alone cannot establish that shutdown avoids
persistent writes. The trial left Sofia running until normal reboot
and made no media driver changes.

## Service shutdown paths, 2026-12-16

The archived wireless daemon registers the same handler for TERM,
INT and HUP. That handler calls a routine that deletes the wireless
interface, creates it again in managed mode, brings it up and resets a
RAM-backed status file. This is separate from the wired Ethernet link.
The normal handler is unsuitable for an unchanged-network trial.

The startup script launches the daemon in the background. The saved
process tree shows PID 1 as its parent. That does not rule out a restart
by another service. The daemon holds VI and MMZ, so suspending it alone
cannot release the stock drivers.

The archived ISP process handles TERM differently. The direct branch
writes a diagnostic to stderr, sets a shutdown value and calls a routine
that can wait for a worker thread. A successful signal delivery does
not establish exit. Check the process and device holders separately.

In Sofia the offline review found 99 direct branch sites to a wrapper
for registering exit callbacks. These are potential registrations,
not a count of callbacks installed on the running camera. Indirect
calls remain unresolved. No termination signal was sent in this review.

## Physical release of the wireless daemon, 2026-12-16

The camera used Ethernet for the management connection. With the
independent 15-second stock reboot timer armed and verified, a RAM helper
checked the wireless daemon's executable, parent, start time, VI and MMZ
handles and absence of observed flash handles or flash mappings. It
suspended the daemon, repeated the checks and forcibly stopped only that
process to avoid its normal Wi-Fi reconfiguration handler.

The post-stop scan found no wireless daemon. The only selected device
descriptors that disappeared were its VI and MMZ handles. The route
table and interface indices, flags and operational states matched between
samples. The stock main encoder sequence advanced from 3537 to 3543.
This does not establish continued Wi-Fi service or exclude transient
changes between snapshots.

| Module | Total references before | After | After subtracting listed holders |
| --- | ---: | ---: | ---: |
| vi | 3 | 2 | 1 |
| mmz | 7 | 6 | 2 |
| log | 3 | 2 | 2 |

The [reference checker](../tools/check-x4c-refs.py) counted 14 residual
references before and 12 after across the eleven media modules listed
above, excluding log. Sofia and the ISP process still held VI and MMZ.
No module was unloaded. No watchdog settings were changed.

The timer rebooted the camera. The boot ID changed and uptime fell
from 501.31 to 17.67 seconds. Both Sofia and the wireless daemon were
present again. Host ffprobe received 12 stock HEVC packets at 1920×1080.

### 2026-12-16 — Launcher held through the stock reboot timer

On the wired board, the launcher stayed suspended for 30 consecutive
100 ms checks. The encoder sequence advanced from 2171 to 2194.
Sofia retained the watchdog descriptor. The module lists matched.
The helper left the launcher suspended for the independent reboot.
This trial did not stop Sofia separately or initialize OpenIPC.

Both Sofia raw flash descriptors referred to the boot partition.
Its pre-trial hash matched the archived backup and the post-boot hash.
Four monitored launcher paths were absent at both snapshots. These
checks cannot exclude transient writes or changes elsewhere.

The boot ID changed and uptime fell from 298.24 to 17.68 seconds.
Sofia and the wireless daemon returned. Host ffprobe received 12 stock
HEVC packets at 1920×1080. OpenIPC capture remains unverified.

### 2026-12-17 — Normal Sofia exit on wired stock firmware

With the independent stock reboot timer armed and the launcher paused,
Sofia received one normal termination request. Two samples showed Sofia
in zombie state, its launcher still stopped and no remaining monitored
Sofia descriptors. Both post-exit module snapshots agreed.

| Stock module | References before | After |
| --- | ---: | ---: |
| venc | 1 | 0 |
| sys | 1 | 0 |
| xm_wdt | 1 | 0 |
| vi | 3 | 3 |
| mmz | 7 | 7 |

Residual references across the eleven media modules fell from 14 to
12. The ISP process still held VI, MMZ, region, H.265, JPEG, VB and ISP
descriptors. The wireless daemon still held VI and MMZ. Stopping Sofia
alone leaves the media stack in use. A zero watchdog module count does
not establish whether the hardware watchdog was still counting.

No drivers were changed. The boot partition hash matched the archived
backup before and after the trial. All four monitored launcher paths
remained absent at both checks. Other writes cannot be excluded.

The boot ID changed, uptime fell from 24895.82 to 17.67 seconds and
host ffprobe verified 12 stock HEVC packets at 1920×1080 over Ethernet.
No upstream video was attempted.

### 2026-12-17 — All eleven stock media modules reached zero residual references

Two wired trials used the independent stock reboot timer and kept the
launcher suspended. Each trial left the stock modules loaded. The
[reference checker](../tools/check-x4c-refs.py) subtracts named module
dependencies from the kernel reference counts.

| Services stopped | Before | First sample | Later sample |
| --- | ---: | ---: | ---: |
| Sofia and ISP | 14 | 12 | 2 |
| Wireless daemon, Sofia and ISP | 14 | 10 | 0 |

In the first trial the ISP was still present with five threads in the
first sample and gone in the later sample. The wireless daemon held VI
and MMZ descriptors, matching the two remaining residual references.
The stock ISP termination handler waits for an internal worker, so
a single early snapshot can miss the release.

In the combined trial the later scan found no monitored media descriptors.
One module still depended on VI and four depended on MMZ. All eleven
media modules had zero residual references individually. The separate
log module also reached zero. Ethernet route and interface snapshots
matched the baseline. This establishes a window to assess driver
handoff. It does not prove that DMA stopped or unloading is safe.

Both trials produced a new boot ID, restored Sofia, ISP and the wireless
daemon, and returned 12 stock 1920×1080 HEVC packets to host ffprobe.
The boot partition hash matched the archive before and after each trial.
Four monitored launcher paths were absent at both checks in each trial.
These checks cannot exclude changes elsewhere. No OpenIPC capture yet.

### 2026-12-17 — Video input interrupts continued after service release

A second combined release on wired stock firmware reached zero residual
references across the eleven media modules. Two matching late module
snapshots bracketed the final interrupt samples. Counts sum both CPUs.

| Interrupt | Running delta (1.09 s) | After release (1.30 s) |
| --- | ---: | ---: |
| 68 · vi_yuv_store | 131 | 156 |
| 77 · h265 | 62 | 0 |
| 78 · jpeg | 0 | 0 |
| 87 · vicu_bayer_irq0 | 22 | 0 |

Video input continued at about 120 interrupts per second. Interrupt
counts alone cannot establish DMA activity or memory safety. The quiet
encoder interval cannot exclude a later interrupt.

In the archived stock modules, closing VI decrements a reference count.
The VI channel disable path clears a software flag under a lock. Neither
path directly stops the hardware. HEVC and JPEG cleanup both unmap
registers before freeing their interrupts, and their interrupt handlers
read those mappings. A late interrupt during removal could therefore
reach unmapped registers. No driver was removed.

The independent reboot changed the boot ID and restored stock services.
Host ffprobe verified 12 stock 1920×1080 HEVC packets over Ethernet.
The boot partition hash matched the archive before and after the trial.

### 2026-12-17 — SC223A standby stopped the observed VI interrupt activity

On the physical wired board the three stock services released all
residual references across the eleven media modules. VI interrupts
continued. A RAM helper verified the SC223A ID, variant and active
stream state, issued the single SmartSens stream-off write used by
upstream, and read back standby. The stock drivers stayed loaded.

| Interval | Seconds | VI interrupt delta |
| --- | ---: | ---: |
| Stock video running | 1.15 | 138 |
| Services stopped, before standby | 0.54 | 66 |
| Across the write and settling delay | 0.56 | 18 |
| Settled standby | 1.08 | 0 |

All nine monitored interrupt counters were unchanged in the final
interval. The two surrounding module snapshots matched. This short
quiet interval does not establish DMA completion or safe driver removal.

The independent stock reboot changed the boot ID and restored Sofia,
ISP and the wireless daemon. Host ffprobe received 12 stock HEVC packets
at 1920×1080 over Ethernet. The boot partition hash matched the archive
before and after the trial. The four monitored launcher paths were
absent at both checks. No upstream capture was attempted.

### 2026-12-17 — Device identity checks and the stock handoff gap

The offline Cortex-A5 capture build now checks MMZ and the sensor bus
as well as the other required character devices. For each of nine misc
devices it compares the device number with both the kernel misc registry
and sysfs. It also checks the physical memory device separately.
The host test exercised 800 simulated combinations, including stale
numbers, duplicate registrations, missing nodes and symlinks. No driver
was loaded and these checks have yet to run on the camera.

The upstream [VPSS online worker](https://github.com/OpenIPC/openxiongmai/blob/19e7466e64533e669e5b85df9b176a5285af2b00/drivers/xm530v200_vpss/xm530v200_vpss.c#L902-L936)
clears store controls when its tracked online dimensions change to zero.
That state starts at zero in a newly loaded module. The
[group stop operation](https://github.com/OpenIPC/openxiongmai/blob/19e7466e64533e669e5b85df9b176a5285af2b00/drivers/xm530v200_vpss/xm530v200_vpss.c#L1216-L1227)
changes a software flag. Neither path establishes completion of pending
stock VI memory writes before buffer reuse. The reviewed VPSS source
matched at revisions 76bfc5b and 19e7466.

### 2026-12-17 — Passive device checks on stock hardware

A separate RAM-only probe ran the same module and device checks as the
offline capture build. Both correctly rejected the stock configuration.
The probe verified matching device numbers for h265, venc_info, rgn,
isp, sys, vb, mmz and i2c0 across the device nodes, kernel misc registry
and sysfs. The memory device also matched. VPSS was absent from both
the registry and the device directory.

The live device directory was tmpfs and the hotplug helper was mdev.
The archived startup script also selects mdev. Automatic node creation
after driver replacement remains untested. The probe opened no media
or sensor devices. No drivers were changed.

Ethernet remained up during the check. The boot ID changed after the
stock reboot and ffprobe received 12 stock 1920×1080 HEVC packets.
The boot partition hash matched across the reboot.

### 2026-12-17 — First physical OpenIPC media hot-swaps

Two Ethernet sessions ran on the stock kernel with a 300-second
fallback reboot armed. Both released the stock services, put SC223A in
standby, unloaded 13 stock modules and loaded 13 nightly OpenIPC modules
from RAM. VPSS appeared and both MMZ parameters matched the 34 MiB
Linux / 30 MiB video split. Neither session booted an OpenIPC kernel.

| Attempt | Capture result |
| --- | --- |
| 1 | SC223A online selected. Capture returned 1 without a clip. |
| 2 | One 1920×1080 stream configured at 12 fps. Encoder creation succeeded. The first VENC_GET_FRAME returned errno 512. |

The second failure occurred before encoding frame zero. The reviewed
VENC source can return that error after an interrupted or timed-out
queue wait or an empty dequeue. The cause is unresolved. There were
no H.265 bytes to decode. Both reboots restored stock VI, removed the
open modules and returned 12 stock 1920×1080 HEVC packets to ffprobe.
The boot partition hash matched the archive before and after each run.

The next diagnostic is to sample ISP, VPSS and VENC activity at the
failed frame request before teardown. Runs paused after two failures.

SHA-256 of the sorted OpenIPC module checksum lines, including a final
newline, was `140d502fbc345f581840ac59c72b5094fd11c730439b5ade06283d4d77831e93`.
The layout include hash was `42d6b1ca13fec296a33bbacca58fb9a89cd93015618c680f426ed45646c3c895`.

### 2026-12-18 — Offline BPU, physical SC223A

Applied the [upstream height rule](https://github.com/OpenIPC/openxiongmai/commit/80e89118b8)
to the previous capture build and added diagnostic reads at frame retrieval.
Module and layout hashes matched the previous trial. Capture executable SHA-256
was `391fd92a24627a00a6f9689ccb3e84e24846036fcf4a966426671dc30f6fd94b`.

All 13 open modules loaded. VPSS and the 30 MiB video pool passed checks.
The library selected offline processing at height 1080 and configured one
1920×1080 stream at 12 fps. During encoder creation the MMZ driver reported
`out of memory stream_chn 100000` (hexadecimal size, 1 MiB). The allocator
returned no physical block. No frame request ran, so the earlier online
first-frame failure remains unresolved. No H.265 bytes were available.

Stock VI and 12 stock 1920×1080 HEVC packets were verified after reboot.
The boot partition hash was unchanged. The next candidate is a single
1280×720 output with the same sensor mode, frame rate and memory split.

### 2026-12-18 — First physical H.265 decode, 720p

The X4C-WQ produced H.265 from its SC223A with the stock kernel, 13 open
media modules and libxmv200 in RAM. The sensor stayed at 1920×1080 with
offline BPU processing. Changing the single output to 1280×720 at 12 fps
allowed encoder creation with the same 30 MiB video pool.

The recorder stopped at its 4 MiB limit before writing frame 62. The
private file copied over Ethernet contained 4,171,377 bytes. Host ffprobe
counted 61 HEVC frames at 1280×720. Strict ffmpeg decode produced 61 frames.
Both exited 0 with empty error logs. This covers about 5.1 seconds at the
configured rate, short of the planned 10–20 seconds. Stock 1080p RTSP
returned after reboot and the boot partition hash matched.

SHA-256 digests for reproduction

- Sorted module checksum lines including final newline — `140d502fbc345f581840ac59c72b5094fd11c730439b5ade06283d4d77831e93`
- Layout include — `9c554b59729cb1e872ecfd1962e24f6572fcf8b4f674d4d8cc5d9971738f6133`
- Tuning table — `9492b1987bf0c5b2903b75d5358e498b0b4cbd158c1ac9794502571fc102e5e2`
- Capture executable — `ea0e1fe5fac24cae2a75dba6168b668a80e85cc8a98766eb15a829ac750c40a8`

Next, keep the 720p layout and limit encoded size for a full 12-second
capture before testing Majestic RTSP from RAM. OpenIPC kernel boot remains
unverified.

### 2026-12-18 — Full 12-second physical capture

Kept the 720p layout, tuning and modules above. Set H.265 CBR to
1,536 kbps with initial QP 43, range 35–51 and GOP 24. The A5 capture
executable SHA-256 was
`cc280079d3f32336301099b812375ab0e1d8ad29c61017024c722802a299986e`.

The recorder completed all 144 frames at 12 fps within the 4 MiB limit.
The private RAM capture copied over Ethernet was 2,186,381 bytes.
Host ffprobe counted 144 HEVC frames at 1280×720. Strict ffmpeg decode
also returned 144 frames. Both exited 0 with empty error logs. Stock
1080p RTSP returned after reboot and the boot partition hash matched.

### Majestic from RAM — startup blocked before RTSP

Both attempts loaded all 13 modules and passed VPSS and memory checks.
The first startup check failed without a usable log. On the second run,
direct process supervision recorded Majestic Lite master+f4789af reaching
SSL initialization, reporting a missing CA bundle and shutting down with
exit code 0 after 0.06 seconds. No Majestic stream was verified. Both
reboots restored stock 1080p RTSP and the boot partition hash matched.

The pinned nightly contains the omitted `/etc/ssl/certs/ca-certificates.crt`
(75,924 bytes, 53 certificates). Next trial should include this file in
the temporary filesystem and require decoded RTSP frames for a pass.

### 2026-12-18 — Physical Majestic RTSP pass

Adding the pinned nightly CA bundle to the temporary filesystem cleared
the SSL startup failure. All 13 stock media modules were replaced with
the same 13 open modules in RAM. VPSS and the 30 MiB memory pool passed.
Majestic Lite master+f4789af reported one SC223A input and a single
1280×720 H.265 stream at 12 fps, CBR 1,536 kbps. Host ffprobe decoded
36 frames over RTSP/TCP with an empty error log on a separate test port.

The stock kernel remained in control. Reboot restored stock VI and
1920×1080 RTSP, with 12 HEVC packets verified. The boot partition hash
matched. This short test does not establish sustained operation or
OpenIPC kernel boot. See the [Ethernet installation review](x4c-ethernet-review.md).

SHA-256

- Majestic — `85c31f95a181bf15c1a7af848bf726b737e8aab78bd0c09560108eebe76ce9a2`
- Inline layout and settings file — `358a7491dec20cfd27263f6225bce654bf06b81012c177f27df59413ee858955`
- CA bundle — `215d5246b6263799fbce4a61f8f055ae261a47a9223b52db1b5b83257bffe141`

### 2026-12-18 — Two-minute Majestic trial interrupted by reboot

The same 720p12 configuration reached the RTSP listener. The host started
one RTSP/TCP decoder, with a second connection planned after 120 seconds.
The test supervisor allowed 190 seconds and the recovery timer remained
at 300 seconds. Management dropped before the first measurement finished.
The last of eight samples arrived 40.96 seconds into the probe. Majestic
resident memory stayed within 4,420–4,428 KiB and free memory within
4,564–4,704 KiB. No completed frame report was saved. Neither continuous
decoding nor reconnect was verified.

The boot ID changed. Stock uptime at the post-check was 45.81 seconds,
about six seconds longer than the time since the host requested reboot.
This indicates an earlier restart roughly 47 seconds into the probe.
The recovery timing assertion failed, but stock services, stock VI and
12 packets of 1080p HEVC returned. The boot partition hash matched.
The reset cause is unknown. Stop here before another live test. Preserve
incremental host frame timestamps and the original error on any future run.
