"""Summarize native Windows diagnostics for a run or a live pad segment."""
import argparse
import csv
import math
import re
from collections import Counter
from pathlib import Path
from statistics import median


def oakvale_segment(run):
    """Estimate a matched sample from the observed log clock, not game state."""
    seen_area = False
    lock_us = None
    with (run / "timeline.tsv").open(encoding="utf-8-sig", newline="") as f:
        for event in csv.DictReader(f, delimiter="\t"):
            line = event.get("log") or ""
            if "oakvale.wma" in line.lower():
                seen_area = True
            if seen_area and "pacing: 30 fps" in line and "locked to it" in line:
                lock_us = int(event["observed_qpc_us"])
                break
    if lock_us is None:
        raise ValueError("No Oakvale audio followed by 30 FPS lock. Select flips manually.")
    # The reference began 2.2 s after the observed lock and lasted 53.902 s.
    with (run / "frames.csv").open(encoding="ascii", newline="") as f:
        frames = [(int(r["flip"]), int(r["flip_us"])) for r in csv.DictReader(f)]
    eligible = [(i, t) for i, t in frames if t >= lock_us + 2_200_000]
    if len(eligible) < 2:
        raise ValueError("No usable frame interval after the Oakvale lock")
    start, first_us = eligible[0]
    end = max(i for i, t in eligible if t <= first_us + 54_000_000)
    return start, end


def two_second_cluster(starts):
    """Largest count of stall starts in a 200 ms band modulo two seconds."""
    phases = sorted(t % 2_000_000 for t in starts)
    wrapped = phases + [t + 2_000_000 for t in phases]
    best = right = 0
    for left, phase in enumerate(phases):
        while right < len(wrapped) and wrapped[right] - phase <= 200_000:
            right += 1
        best = max(best, right - left)
    return best


def gl_boundaries(times):
    """Measure N -> N+1 at 600-flip boundaries, even with reporting off."""
    edges = [(i, (times[i+1]-t)/1000) for i, t in times.items()
             if i > 0 and i % 600 == 0 and i+1 in times]
    if not edges:
        return
    others = [(times[i+1]-t)/1000 for i, t in times.items()
              if i % 600 and i+1 in times]
    values = [v for _, v in edges]
    print(f"GL boundaries n={len(edges)} median={median(values):.2f} ms "
          f"max={max(values):.2f} ms >50ms={sum(v > 50 for v in values)}")
    if others:
        print(f"Other flips median={median(others):.2f} ms "
              f">100ms={sum(v > 100 for v in others)}/{len(others)}")
    print("  ms after flip " + " ".join(f"{i}={v:.2f}" for i, v in edges))


def frame_times(path, start=None, end=None, log=""):
    with path.open(newline="", encoding="ascii") as f:
        rows = [tuple(map(int, row)) for row in csv.reader(f)
                if row and row[0] != "flip" and (start is None or int(row[0]) >= start)
                and (end is None or int(row[0]) <= end)]
    if any(len(row) != 4 for row in rows):
        raise ValueError("Invalid frame record")
    if len(rows) < 2:
        raise ValueError("Need two or more frames in the selected range")
    if any(b[0] != a[0] + 1 for a, b in zip(rows, rows[1:])):
        raise ValueError("Missing or out-of-order flip IDs")
    times = {r[0]: r[1] for r in rows}
    elapsed = (rows[-1][1] - rows[0][1]) / 1e6
    if elapsed <= 0:
        raise ValueError("Invalid elapsed time")
    print(f"Flips {rows[0][0]}..{rows[-1][0]} elapsed={elapsed:.3f}s "
          f"mean FPS={(len(rows)-1)/elapsed:.2f}")
    gl_boundaries(times)
    for a, b, label in ((1, 2, "Flip to pickup"), (2, 3, "Pickup to return"),
                        (1, 3, "Flip to return")):
        values = sorted((r[b] - r[a]) / 1000 for r in rows if r[a] and r[b] and r[b] >= r[a])
        if values:
            stats = " ".join(f"p{q}={values[math.ceil(q * len(values) / 100)-1]:.2f}"
                             for q in (50, 95, 99))
            print(f"{label} ms {stats} valid={len(values)}/{len(rows)}")
    reports = set(map(int, re.findall(r"\[GPU\] [\d.]+ fps \((\d+) flips\)", log)))
    delays = [(times[i+1]-times[i])/1000 for i in reports if i in times and i+1 in times]
    if delays:
        print(f"Intervals immediately after reports: n={len(delays)} "
              f"min={min(delays):.2f} max={max(delays):.2f} ms "
              f">250ms={sum(v > 250 for v in delays)} total={sum(delays)/1000:.3f}s")
    for column, label in [(1, "Guest flip"), (2, "Window pickup"), (3, "Show return")]:
        points = [(r[0], r[column]) for r in rows if r[column]]
        gaps = sorted(((b - a) / 1000, j) for (_, a), (j, b) in zip(points, points[1:]))
        if not gaps:
            continue
        n = len(gaps)
        if gaps[0][0] < 0:
            raise ValueError("Non-monotonic frame clock")
        percentiles = " ".join(f"p{q}={gaps[math.ceil(q*n/100)-1][0]:.2f}" for q in (50, 95, 99))
        counts = " ".join(f">{t}ms={sum(ms > t for ms, _ in gaps)}" for t in (50, 100, 250))
        print(f"{label} intervals={n} ms {percentiles} max={gaps[-1][0]:.2f} "
              f"at flip {gaps[-1][1]} {counts}")
        starts = [a for (_, a), (_, b) in zip(points, points[1:]) if b - a > 100_000]
        span = points[-1][1] - points[0][1]
        if span > 0:
            print(f"  >100ms/min={len(starts)*60_000_000/span:.2f} "
                  f"starts in densest 200ms band modulo 2s={two_second_cluster(starts)}/{len(starts)}"
                  if starts else "  >100ms/min=0.00 (no stalls to cluster)")


def summarize(log, after=None, from_flip=None, to_flip=None):
    if after:
        marker = f'PAD: live "{after}"'
        if log.count(marker) != 1:
            raise ValueError(f"Expected one occurrence of {marker}, found {log.count(marker)}")
        log = log.split(marker)[1]
    elif from_flip is not None:
        # Start at the first reported counter at or above the requested flip.
        reports = re.finditer(r"\[GPU\] [\d.]+ fps \((\d+) flips\)", log)
        first = next((m for m in reports if int(m[1]) >= from_flip), None)
        if first is None:
            raise ValueError(f"No GPU report at or above flip {from_flip}")
        print(f"First report: {first[1]} flips")
        log = log[first.start():]

    if to_flip is not None:
        reports = re.finditer(r"\[GPU\] [\d.]+ fps \((\d+) flips\)", log)
        stop = next((m.start() for m in reports if int(m[1]) > to_flip), len(log))
        log = log[:stop]
    fps = [float(v) for v in re.findall(r"\[GPU\] ([\d.]+) fps \(\d+ flips\)", log)]
    if not fps:
        raise ValueError("No GPU FPS reports in selected segment")
    print(f"FPS reports={len(fps)} min={min(fps):.2f} median={median(fps):.2f} max={max(fps):.2f}")
    if median(fps):
        print(f"Interval at median FPS: {1000 / median(fps):.2f} ms")
    for label, pattern in [
        ("Backend", r"\[GPU\] render ([\d.]+) ms/frame avg"),
        ("Idle hook", r"idle hook ([\d.]+) ms/frame"),
        ("Cap sleep (per report)", r"\[GPU\] frame cap \d+: waits \d+ slept ([\d.]+) ms"),
    ]:
        values = [float(v) for v in re.findall(pattern, log)]
        if values:
            print(f"{label}: n={len(values)} median={median(values):.2f} max={max(values):.2f} ms")

    windows = re.findall(r"\[KERNEL\] park: \d+ guest threads, all parked ([\d.]+)% of (\d+) ms", log)
    duration = sum(int(ms) for _, ms in windows)
    if duration:
        weighted = sum(float(pct) * int(ms) for pct, ms in windows) / duration
        print(f"All guest threads parked: {weighted:.2f}% across {len(windows)} windows ({duration} ms)")

    # IRQ and APU summaries cover their own windows, which can straddle the cut.
    # A repeated wait warning may refer to the same pending interrupt.
    waits = re.findall(r"\[IRQ\] wait: [^\r\n]+", log)
    callers = Counter()
    for line in waits:
        site = re.search(r"raised from host (\w+)", line)
        callers[site[1] if site else "unknown"] += 1
    peaks = re.findall(r"\[IRQ\] posted [^\r\n]*longest wait ([\d.]+)/([\d.]+)/([\d.]+) ms", log)
    if waits or peaks:
        print(f"IRQ warnings={len(waits)} by host return (this run only): {dict(callers)}")
    if peaks:
        maxima = [max(map(float, column)) for column in zip(*peaks)]
        print(f"IRQ peak ms over {len(peaks)} reports: VBlank={maxima[0]:.2f} "
              f"APU={maxima[1]:.2f} OHCI={maxima[2]:.2f}")
        print("IRQ reports with max >100 ms: " + " ".join(
            f"{name}={sum(float(v) > 100 for v in column)}/{len(peaks)}"
            for name, column in zip(("VBlank", "APU", "OHCI"), zip(*peaks))))
    overdue = re.findall(r"OHCI controller overdue, last pass (\d+) ms ago", log)
    if overdue:
        print(f"OHCI sampled max age at timeout={max(map(int, overdue))} ms")
    shaders = re.findall(r"\[GPUGL\] shaders: (\d+) compiled off the draw path, "
                         r"(\d+) batches skipped while compiling, ([\d.]+) ms waited", log)
    if shaders:
        compiled, skipped, waited = zip(*shaders)
        print(f"Shader reports (may overlap segment boundaries): compiled={sum(map(int, compiled))} "
              f"skipped={sum(map(int, skipped))} waited={sum(map(float, waited)):.1f} ms")
    audio = re.findall(r"\[APU\] health [^\r\n]*? underruns=(\d+) [^\r\n]*?gap_max_ms=([\d.]+)", log)
    if audio:
        print(f"APU windows={len(audio)} underruns={sum(int(u) for u, _ in audio)} "
              f"max gap={max(float(g) for _, g in audio):.2f} ms")
    print(f"FPS reports below 1: {sum(v < 1 for v in fps)}/{len(fps)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Run directory containing err.log")
    segment = parser.add_mutually_exclusive_group()
    segment.add_argument("--after", help="Unique live pad event, e.g. lup:4200")
    segment.add_argument("--from-flip", type=int, help="First GPU counter to include for physical pad runs")
    segment.add_argument("--oakvale", action="store_true",
                         help="Estimate up to 54 s after Oakvale audio and 30 FPS lock using timeline.tsv")
    segment.add_argument("--oakvale-full", action="store_true",
                         help="From the same estimated Oakvale start through the last recorded flip")
    parser.add_argument("--to-flip", type=int, help="Last GPU counter to include (inclusive)")
    parser.add_argument("--frames-only", action="store_true", help="Use frame clock without periodic GPU reports")
    args = parser.parse_args()
    try:
        if args.oakvale or args.oakvale_full:
            if args.to_flip is not None:
                raise ValueError("Use --from-flip with --to-flip instead of automatic selection")
            args.from_flip, args.to_flip = oakvale_segment(args.run)
            if args.oakvale_full:
                args.to_flip = None
            args.frames_only = True
            print("Estimated sample from observed log times. Verify gameplay and exclude menus.")
        log = (args.run / "err.log").read_text(encoding="utf-8", errors="replace")
        if args.frames_only and args.after:
            raise ValueError("Use --from-flip with --frames-only")
        if not args.frames_only:
            summarize(log, args.after, args.from_flip, args.to_flip)
        frames = args.run / "frames.csv"
        if (frames.exists() or args.frames_only) and not args.after:
            frame_times(frames, args.from_flip, args.to_flip, log)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    exit_file = args.run / "exit.txt"
    if exit_file.exists():
        raw = exit_file.read_bytes()
        print(raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "utf-8-sig", errors="replace").strip())
