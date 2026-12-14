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
and two DVP pairs. The next test will check the vendor module interfaces
before attempting a bounded RAM capture. Success requires a private copy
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
