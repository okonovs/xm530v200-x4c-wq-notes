"""Offline boundary cases for the host timing check."""
from pathlib import Path
import runpy

check = runpy.run_path(str(Path(__file__).with_name('check-stream-duration.py')))['check']


def journal(rate=12, speed=1):
    now = 0
    for leg, seconds in [('live', 120), ('reconnect', 5)]:
        now += 10**9
        yield dict(kind='connect', ns=now, leg=leg)
        start = now
        for i in range(round(rate * seconds) + 1):
            now = start + round((i+1)*1e9 / rate / speed)
            yield dict(kind='frame', ns=now, leg=leg, n=i+1, pts_90k=round(i*90000/rate))
        yield dict(kind='end', ns=now, leg=leg, rc=0, count=i+1)


def reject(rows):
    try:
        check(rows)
    except ValueError:
        return
    raise AssertionError('false pass')


rows = list(journal())
assert len(check(rows)) == 2
reject(journal(speed=100))
reject(journal(rate=12.5))
reject(rows[:1443])
reject(rows[:-1])
reject(rows[:50] + rows[51:])
reject(rows + [dict(kind='error', ns=rows[-1]['ns'])])
for index, change in [(2, dict(pts_90k=12000)), (-1, dict(rc=1)), (-1, dict(count=1))]:
    altered = rows.copy()
    altered[index] = dict(rows[index], **change)
    reject(altered)
print('Host timing checks passed')
