"""Offline regression for the S95majestic crash window, with no upgrade lock."""
from itertools import product

CRASH_SIGNALS = {4, 6, 7, 8, 9, 10, 11}


def simulate_supervision(exits, backoff, window, limit, crash_signals=CRASH_SIGNALS):
    """Model the S95majestic supervise loop over synthetic exit events.

    exits: list of (uptime_seconds, exit_code). Simulates restarts until the
    loop stops (clean exit, terminal signal, or crash-limit) or events end.
    Returns dict with restarts, delays, loop_triggered, stop_reason.
    """
    restarts = 0
    delays = []
    recent = []
    stop_reason = None
    for uptime, rc in exits:
        crashed = rc > 128 and (rc - 128) in crash_signals
        if not crashed:
            stop_reason = "clean_or_terminal"
            break
        # S95majestic prunes the crash list against the current time on every
        # event; stale entries never count toward LIMIT.
        recent = [t for t in recent if uptime - t < window]
        recent.append(uptime)
        n = len(recent)
        if n >= limit:
            stop_reason = "crash_limit"
            break
        # S95majestic: cut -f"$n" is 1-based, so index is n-1.
        idx = min(n - 1, len(backoff) - 1)
        delays.append(backoff[idx])
        restarts += 1
    if stop_reason is None:
        stop_reason = "events_exhausted"
    return {
        "restarts": restarts,
        "delays": delays,
        "loop_triggered": stop_reason == "crash_limit",
        "stop_reason": stop_reason,
    }


def check(times):
    exits = [(t, 139) for t in times]
    result = simulate_supervision(exits, [5, 30, 120], 600, 5)
    delays = []
    for i, t in enumerate(times):
        count = sum(t - prev < 600 for prev in times[:i + 1])
        if count >= 5:
            break
        delays.append([5, 30, 120, 120][count - 1])
    expected = (delays, len(delays) < len(times))
    if (result["delays"], result["loop_triggered"]) != expected:
        raise AssertionError((times, result, expected))


if __name__ == "__main__":
    check([0, 200, 350, 490, 600])
    for gaps in product([125, 150, 200, 599, 600], repeat=4):
        times = [0]
        for gap in gaps:
            times.append(times[-1] + gap)
        check(times)
    print("626 rolling-window checks passed")
