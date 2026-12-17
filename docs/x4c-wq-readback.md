# Physical X4C-WQ readback, 2026-12-14

The owner-authorized RAM-only test identified a **SmartSens SC223A** on the
stock camera. The open pipeline still needs a physical capture and host decode.

| Live source | Result |
| --- | --- |
| [ID reader](../tools/x4c-id.c) | I²C bus 0, 7-bit address `0x30`. Registers `0x3107/08` returned `0xcb3e`, and `0x801b` returned zero. |
| Stock media status | Sensor ID 41, linear MIPI, 1928×1088 active, 1920×1080 VI, BPU and VPSS online |
| Boot and module status | Linux 3.10.103+, 34 MiB kernel allocation, 30 MiB MMZ. Vendor vi, isp, venc and hevc loaded. |
| Recovery | After the reboot request, host ffprobe received 12 stock HEVC packets at 1920×1080 over RTSP. |

SC223A and SC223AP share a chip ID. The zero variant byte selects SC223A
under the [upstream detection rule](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/board.c#L567-L576).
The reader reports unknown on a failed variant read. The executable matched
the host copy byte for byte before running in RAM. No flash writes were made.

## Check the layout offline

Set `SDK` to an openxiongmai checkout at the revision linked above.
From the root of this repository, run

```sh
lib="$SDK/libraries/libxmv200"
tmp=$(mktemp -d)
cc -I"$lib" tools/check-x4c-layout.c "$lib/layout.c" -o "$tmp/check"
"$tmp/check" < docs/x4c-wq.conf
```

The [one-stream layout](x4c-wq.conf) passed the host round trip. A test
substituting SC223AP failed as expected. The 20 fps setting is a target.
The crop, lane count, clocks and GPIO assignments still need hardware checks.

The host build produced a static ARM xmv200-test and validated 66 tunings
and two DVP pairs. The stock interface check below blocked capture.
Success requires a private copy
of sensor-origin upstream H.265, error-free ffprobe and ffmpeg results,
frame count, dimensions and hashes of the modules and configuration.

## Host check for incomplete captures

The [pinned encoder test](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/tools/xmv200-test/main.c#L350-L367)
increments its frame count without checking the write or final close result.
Compare both host counts with the requested total on the copied file.

For an offline control, a synthetic 1920×1080 HEVC stream at 20 fps gave
200 frames in ffprobe and 200 in ffmpeg with zero decode errors. A stream
copy ending after 199 complete frames also decoded cleanly. The explicit
200-frame check rejected that copy. Neither sample came from the camera.

## Physical capture preflight, 2026-12-15

The stock kernel exposes `/dev/vi`, `/dev/sys`, `/dev/venc_info` and
`/dev/h265`. It has no `/dev/vpss`, no vpss entry in `/proc/misc` and no
separate vpss module in `/proc/modules`. The online VPSS status in the
stock diagnostic interface does not establish a userspace device.

For the [XM530V200 chip entry](https://github.com/OpenIPC/openxiongmai/blob/225541df0536089ee5812758593efc5012a02ebe/libraries/libxmv200/chip.c#L39-L60),
[layout startup](https://github.com/OpenIPC/openxiongmai/blob/225541df0536089ee5812758593efc5012a02ebe/libraries/libxmv200/board.c#L1150-L1189)
requires that device before MMZ reset. Both files matched the pinned
76bfc5b build sources byte for byte. The [low-memory online path](https://github.com/OpenIPC/openxiongmai/blob/225541df0536089ee5812758593efc5012a02ebe/libraries/libxmv200/board.c#L432-L457)
also checks for open_isp and open_vpss. The nightly includes both modules.
Compatibility with this stock kernel remains unverified.

The vendor-only trial stopped at preflight. Stock service shutdown has
watchdog and persistent logging implications. No upstream initialization,
module replacement or capture was attempted. After a stock reboot the host
received 12 HEVC packets at 1920×1080 over RTSP. This confirms stock recovery
only.

## Offline VI experiment, 2026-12-15

The archived single-camera loader selects vi.ko. The archived driver
compares all five command IDs used by the upstream VI path for init,
channel attributes, enable, disable and bind. Live channel 0 reports
1920×1080 SP420. Command IDs alone cannot prove matching argument layouts,
pixel-format numbering, buffer ownership or encoder setup.

A private ARM build selected VI for one explicit SC223A layout. No
hardware test ran. The host checker below uses upstream's sensor mode
matcher and in-memory register recorder with the real XM530V200 tuning
pack. Its unique online SC223A entry is 1930×1080 and matches linear
1080p MIPI max at **12 fps**. This is a property of that tuning.
It does not measure live output. The original 20 fps layout is unchanged.

With the SDK pinned above and PACK pointing to the directory containing
xm530v200.bin, build on the host without linking the device backend.

```sh
lib="$SDK/libraries/libxmv200"
tmp=$(mktemp -d)
set -- "$lib"/chip.c "$lib"/tunings.c "$lib"/layout.c "$lib"/sns.c
for f in "$lib"/sns_*.c; do
    case "$f" in *_tuning.c|*/sns_registry.c|*/sns_dvp_pairs.c) continue ;; esac
    set -- "$@" "$f"
done
cc -std=gnu99 -O1 -I"$lib" tools/check-x4c-online.c "$@" -o "$tmp/online"
sed 's/^fps 20$/fps 12/' docs/x4c-wq.conf | "$tmp/online" "$PACK"
```

The original layout returns 6 for a rate mismatch. The 12 fps variant
returns zero. Neither result validates a hardware startup sequence.

## Stock VI interface comparison, 2026-12-15

The archived single-camera VI module agrees with the
[upstream VI scaler argument layout](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/board.c)
on the following fields. This is a static comparison against the backup.

- Both the channel attribute and bind handlers copy 20 words of 32 bits
  each. They take the channel from word 1 and the payload from word 4,
  counting from zero.
- Tracing the attribute copy into the driver's channel status display
  gives capture X, Y, width, height, format, destination width and height,
  mirror, flip, source rate and destination rate in that order.
- The display indexes RGB888, YUV444 and SP420 in that order. Format 2
  selects SP420, matching the live stock channel label. The driver's
  buffer calculation also uses 1.5 bytes per aligned pixel for value 2.
- The bind handler stores three consecutive words from the payload.
  This confirms the size and position of the destination tuple. It leaves
  the encoder module number, system binding and frame delivery unverified.

These checks support testing the VI path on this board. No upstream
frames have been captured on the camera.

## Bounded H.265 capture loop, 2026-12-16

[The single-stream loop](../tools/x4c-capture.c) takes an initialized
encoder, an output stream, a byte limit and a monotonic deadline. It
requires channel 0 at 1920×1080 and releases every acquired frame.
The caller must serialize use of the shared 2 MiB buffer, check close
errors and discard partial output on failure. Deadline checks occur
between calls. They cannot interrupt a blocked driver call.

For an offline check, set SDK to openxiongmai revision
`76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34` and run

```sh
tmp=$(mktemp -d)
cc -std=c11 -Wall -Wextra -Werror -I"$SDK/libraries/libxmv200" \
  tools/x4c-capture.c tools/check-x4c-capture.c -o "$tmp/check" &&
  "$tmp/check"
```

With a simulated encoder the check accepted 144 packets at the exact
byte limit. It rejected a one-byte budget shortfall, expiry at the last
frame and an empty final packet. A private ARM build linked successfully.
The check uses synthetic bytes and provides no evidence of video quality,
hardware operation or successful decoding.

## Live stock bindings and buffer mode, 2026-12-16

Two read-only samples of the stock media status started 4.24 seconds
apart. The system binding table and buffer records resolve the encoder
ID and routing questions from the static comparison above.

| Stock route | Output | Change in successful encodes |
| --- | --- | ---: |
| VI 0 → VENC 0 | 1920×1080 H.265 | +89 |
| VI 1 → VENC 1 | 800×448 H.265 | +53 |
| VENC 1 → VENC 2 | 800×448 JPEG, stopped | 0 |

VI 2 sent another 68 frames at 640×240 with no destination listed in
the system binding table. VI 3 showed zero dimensions and no activity.
Neither observation establishes a spare capture path. The tables are
read sequentially and their counters need not align frame by frame.

Both main buffers showed destination ID 7, device 0, channel 0.
The archived system module assigns VI index 16 and VENC index 7.
These match the [upstream constants](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/board.c#L249-L251).

The stock buffer driver reported mode 1 and two main blocks of
3,110,400 bytes each, consistent with SP420 at 1920×1080. The pinned
XM530V200 profile leaves the explicit mode request disabled. A separate
ARM candidate now requests mode 1 and checks the result. It compiled
offline. Whether an explicit request is necessary remains unverified.

Stock network and RTSP recovered after reboot with 12 HEVC packets at
1920×1080. The experimental pipeline was never started on the camera.

## Does opening stock RTSP free a video channel?

On 2026-12-16 the stock camera showed the same two VI to H.265 routes
before, during and immediately after a temporary RTSP reader. Free media
memory stayed at 8,464 KiB. VI 2 continued to send frames and its buffer
failure counter increased. VI 3 showed zero activity in all three samples.

Sofia held the encoder queue and watchdog throughout both ownership
samples. The ISP process and wireless daemon also held VI. The archived
VI driver takes a separate path for channel 3. Its idle counters do not
establish that it accepts another full-resolution stream.

The [upstream frame reader](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/venc.c#L1403-L1442)
gets the channel number with the returned frame. It has no channel
selector on that call. The normal layout startup also resets shared
media memory. Running either operation alongside Sofia could interfere
with stock video. Neither was attempted. Stock network and RTSP recovered
after reboot with 12 HEVC packets at 1920×1080.

## A stock reader outside the encoder queue

The wireless daemon held VI during both live ownership samples. Offline
analysis of the matching stock binary with REA 6.8.0 and Ghidra 12.1.4
found a routine that requests frames from VI channel 1 and releases them
on the same channel. An independent ARM instruction check confirmed the
channel argument and the VI function names. The same channel feeds the
800×448 H.265 stream in the stock binding table.

This establishes a direct VI interface to investigate. The ownership
samples cannot establish when the daemon calls it or whether a second
reader would compete for frames. The next check is how the stock driver
tracks queue depth and buffer ownership across readers. No device was
contacted for this analysis.

## Can a second process read VI without disturbing stock video?

The archived VI driver has one queue per channel. Opening VI increments
a shared counter. Getting a frame removes it from the channel queue.
Setting depth drains that queue before installing the new value. When a
bound channel has nonzero depth, completed frames enter this queue first.
On overflow the oldest frame can continue to the encoder. Releasing a
frame from userspace instead returns it to the free-buffer path. A second
reader can therefore divert frames. We did not attempt it on the camera.

To reproduce the static check with a matching backup, compare the channel
indexing in vi_open, vi_ioctl, vi_set_frame_depth and vi_yuv_store_int
with the list selection in vb_put_buf. The related
[XM535W1 implementation](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/drivers/xm535w1_vi/xm535w1_vi.c#L163-L204)
illustrates this queue policy on a different chip.

The archived wireless daemon checks system uptime before its channel 1
read. It skips that path above 300 seconds. Inside the window it sets
depth 1 and restores 0 on exit. A stock sample near 142 seconds showed
depth 1. Eight later samples past 300 seconds showed 0. This agrees with
the code but does not identify which process last set the depth.

## Which video engine is active?

In a fresh stock session on 2026-12-16, three samples spanning 2.51 seconds
covered the start and end of an RTSP read. The VI store interrupt increased
by 300 and the first Bayer interrupt by 50. The extended VI store and
second Bayer counters stayed at zero. Channel 3 uses the extended path
in the archived module. There is no evidence of an active feed there.
Stock VI parameters were cut=1 and rst=1. The ISP parameter mode was 0.
After reboot the host received 12 stock HEVC packets at 1920×1080.

The [open VPSS driver](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/drivers/xm530v200_vpss/xm530v200_vpss.c)
requests interrupt 68 without sharing. Stock VI already owns it.
Treat these as separate driver configurations. The open online path
also needs the online-mode export from open ISP. The pinned nightly
contains both open modules.

### Check saved status on a host

Use two saved files from the same boot, in the order shown. The check
expects the two CPU columns and GIC format observed on this board.

```sh
cc -std=c11 -Wall -Wextra -Werror tools/check-x4c-modules.c -o check-modules
./check-modules saved-modules saved-interrupts
```

The check requires eight live open modules including open_rgn and the expected owner of
interrupt 68. Exit 0 means the signature matches, 1 means a mismatch,
and 2 means invalid arguments or an input open failure. It cannot verify
exclusive access, kernel compatibility, recovery or a working pipeline.

A private ARM build linked the earlier seven-module check and the bounded capture loop with
unmodified libxmv200 at 76bfc5b. Offline checks accepted a synthetic open
stack and rejected 19 cases including saved stock evidence and mixed
stacks. No open modules were loaded on the camera.

## Majestic layout candidate for the Ethernet test camera

The [ISP fragment](x4c-majestic.yaml) is for offline review. It does
not configure networking, services or driver startup. Do not apply it
to a running camera. Starting the media pipeline still resets shared
resources.

The [pinned nightly](x4c-nightly.md) Majestic executable has SHA-256
`85c31f95a181bf15c1a7af848bf726b737e8aab78bd0c09560108eebe76ce9a2`.
Its ARM Thumb code reads the layout key in the isp section. A space
selects inline text. That path copies into a 2,048-byte buffer and
converts semicolons to newlines before parsing. Use the inline value,
not a path to the text file.

The 111-byte YAML value expanded to the single-sensor layout with
only the rate changed from 20 to 12. The host layout parser at
`76bfc5b` round-tripped it with the expected rate set to 12. The
online checker above matched the SC223A tuning at 12 fps and rejected
the original 20 fps request with status 6. The nightly tuning pack
SHA-256 was `9492b1987bf0c5b2903b75d5358e498b0b4cbd158c1ac9794502571fc102e5e2`.

The tuning reports 1930×1080, the stock active input was 1928×1088,
and the requested output is 1920×1080. The host checks do not establish
physical crop alignment, actual frame rate or successful Majestic startup.

## Sensor output and stock crop stages, 2026-12-16

At 12 fps the host checker reads the final SC223A mode table values
at 0x3208–0x320b in libxmv200 revision `76bfc5b`. They specify
1928×1088, matching active MIPI input in both stock readbacks.
The stock crop report shows VICU at 1930×1088, BPU and VPSS input
at 1920×1088, then driver output at 1920×1080.

The 1930-pixel width therefore also appears downstream on stock.
Keep the candidate layout unchanged until physical testing can check
the crop origin and the tuning's 1080-line window against stock.

## Guarding failed device opens, 2026-12-16

In [board.c at 76bfc5b](https://github.com/OpenIPC/openxiongmai/blob/76bfc5b67b7e26450ddefe2d2087bcf2fbf18f34/libraries/libxmv200/board.c#L1452-L1462),
a failed start forces the started flag before cleanup. With VPSS missing
but SYS and RGN open, cleanup can clear bindings and regions even before
the MMZ reset. A standby write also depends on the sensor driver.

The [X4C-only patch](../tools/x4c-early-close.patch) requires all six
board device opens, including RGN and VB. It skips media teardown for
a failed open and closes the acquired descriptors. In the pinned SDK
checkout, check applicability with `git apply --check /path/to/x4c-early-close.patch`.

A host test substituted device opens, closes, sensor and control calls,
used one sensor with standby enabled and stopped at the MMZ boundary.
With VPSS missing the original attempted three cleanup operations.
With the patch, each of six single-open failures closed all five other
descriptors with zero such calls. With all opens successful, a simulated
MMZ failure still reached teardown. This test excludes actual driver
open/close behavior, ISP shutdown and clock restoration.

The patched private ARM build linked successfully. The module check
accepted one simulated stack and rejected 20 cases including stock.
This does not make startup safe alongside Sofia or establish a watchdog
handoff. No module was loaded or hardware initialized for this check.
