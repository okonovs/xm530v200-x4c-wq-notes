"""Model refresh opportunities offline. No hardware access or live control."""
import json
import math
import sys


def review(rows):
    armed = frame = sample = uptime = offer = None
    connected = pending = False
    count = 0
    previous = -1
    for row in rows:
        kind, now = row['kind'], row['ns'] / 1e9
        if not math.isfinite(now) or now < previous:
            return
        previous = now
        if kind in ('error', 'end', 'rate_mismatch', 'cleanup_reboot_request'):
            return
        if kind == 'arm_request':
            if armed is not None:
                return
            armed = now
            continue
        if armed is None:
            continue
        if now - armed >= 160 or (frame is not None and now - frame > 2):
            return
        if sample is not None and now - sample > 6:
            return
        if kind == 'connect':
            if connected or row['leg'] != 'live' or uptime is None or pending:
                return
            connected = True
        elif kind == 'frame':
            if not connected or row['leg'] != 'live' or row['n'] != count + 1:
                return
            pts = row['pts_90k']
            if count and not 0 < pts - last_pts <= 11250:
                return
            last_pts, frame = pts, now
            count += 1
        elif kind == 'sample':
            current = row['uptime']
            if pending or row['irq79'] != [0] or not math.isfinite(current) or current <= 0:
                return
            if uptime is not None:
                delta = current - uptime
                if delta <= 0 or abs(delta - (now - sample)) > 1:
                    return
            sample, uptime, pending = now, current, True
        elif kind == 'memory':
            if not pending or now - sample > 1 or row.get('rss', 0) <= 0:
                return
            pending = False
            if row['MemFree'] + row['Inactive(file)'] - row['Dirty'] - row['Writeback'] <= 1024:
                return
            if count >= 2 and now - frame <= 1 and (offer is None or now - offer >= 15):
                offer = now
                yield round(now - armed, 3)
        elif kind != 'stage':
            return


if __name__ == '__main__':
    with open(sys.argv[1]) as source:
        print('Hypothetical offsets only (s)', list(review(map(json.loads, source))))
