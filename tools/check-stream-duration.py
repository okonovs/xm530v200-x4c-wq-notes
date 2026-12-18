"""Check timing only in a private host decoder journal. Never print input data."""
import json
import sys
from pathlib import Path


def check(rows):
    pending = [('live', 120), ('reconnect', 5)]
    active = None
    last = -1
    closed = None
    results = []
    for row in rows:
        kind, now = row['kind'], row['ns']
        if type(now) is not int or now < last:
            raise ValueError('host clock')
        last = now
        if kind in ('stage', 'memory', 'sample', 'start', 'arm_request', 'cleanup_reboot_request'):
            continue
        if kind in ('error', 'rate_mismatch'):
            raise ValueError('journal failure')
        if kind == 'connect':
            if active or not pending or (closed is not None and now <= closed):
                raise ValueError('connection sequence')
            active, minimum = pending.pop(0)
            count = 0
            started = now
        if not active or row['leg'] != active:
            raise ValueError('unexpected leg')
        if kind == 'connect':
            continue
        if kind == 'frame':
            pts = row['pts_90k']
            if type(pts) is not int or row['n'] != count + 1:
                raise ValueError('frame sequence')
            if not count:
                first, origin = now, pts
            elif not 0 < pts - prev <= 11250 or now - arrival > 2_000_000_000:
                raise ValueError('frame gap')
            prev, arrival = pts, now
            count += 1
            continue
        if kind != 'end' or row['rc'] != 0 or count < 2 or count != row['count']:
            raise ValueError('decoder exit or count')
        media = (prev - origin) / 90000
        elapsed = (arrival - first) / 1e9
        fps = (count - 1) / media
        if min(media, elapsed) < minimum:
            raise ValueError('duration')
        if abs(fps - 12) > .15:
            raise ValueError('frame rate')
        if now - started > (minimum + 18) * 1e9:
            raise ValueError('deadline')
        results.append((active, count, media, elapsed, fps))
        active, closed = None, now
    if pending or active:
        raise ValueError('incomplete')
    return results


if __name__ == '__main__':
    try:
        with Path(sys.argv[1]).open() as source:
            result = check(json.loads(line) for line in source)
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError):
        sys.exit('Timing incomplete or failed')
    for leg, count, media, elapsed, fps in result:
        print(f'{leg} {count} frames, media {media:.3f}s, host {elapsed:.3f}s, {fps:.4f} fps')
