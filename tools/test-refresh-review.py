"""Synthetic journal for offline fail-closed checks."""
from pathlib import Path
import runpy

review = runpy.run_path(str(Path(__file__).with_name('refresh-review.py')))['review']


def journal():
    yield dict(kind='arm_request', ns=0)
    for i in range(12 * 180):
        ns = round((i / 12 + 16) * 1e9)
        if i:
            yield dict(kind='frame', ns=ns, leg='live', n=i, pts_90k=i*7500)
        if i % 36 == 0:
            yield dict(kind='sample', ns=ns, uptime=200+i/12, irq79=[0])
            yield dict(kind='memory', ns=ns, MemFree=4096, Dirty=0, Writeback=0,
                       rss=4500, **{'Inactive(file)': 0})
        if not i:
            yield dict(kind='connect', ns=ns, leg='live')


rows = list(journal())
assert list(review(rows)) == list(range(19, 160, 15))
for kind, change in [('sample', dict(uptime=1)), ('sample', dict(irq79=[1])),
                     ('memory', dict(MemFree=1024)), ('memory', dict(rss=0)),
                     ('frame', dict(pts_90k=0)), ('frame', dict(kind='end')),
                     ('frame', dict(kind='error')), ('frame', dict(kind='cleanup_reboot_request'))]:
    copy = rows.copy()
    i = next(i for i, r in enumerate(rows) if r['ns'] > 20e9 and r['kind'] == kind)
    copy[i] = dict(rows[i], **change)
    assert list(review(copy)) == [19], change
for missing in [{'frame'}, {'sample', 'memory'}]:
    assert list(review(r for r in rows if r['ns'] < 20e9 or r['kind'] not in missing)) == [19]
print('Offline refresh checks passed')
