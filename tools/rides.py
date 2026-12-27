#!/usr/bin/env python3
"""Builds src/rides.blood: how a car shakes on a street, and how a camera drone drifts while it hovers.

    pip install numpy scipy
    python3 tools/rides.py <folder>

The folder holds the comma2k19 segments named below, as `<route>/<segment>/processed_log/...`, and the flight
logs of the Turbulence Dataset, `*-Airdata.csv`. Sources and licences: docs/recordings.md.
"""
import csv
import io
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt
from scipy.spatial.transform import Rotation

from recordings import written

RATE = 100.0
CUT = 0.5  # Hz. Slower than this is the road's own shape and the driver's foot.
# One car, three steady stretches of ordinary street at 13 to 16 m/s: route, segment, first second, seconds.
STREET = [
    ("b0c9d2329ad1606b|2018-08-17--12-07-08", 41, 2.5, 19.0),
    ("b0c9d2329ad1606b|2018-08-14--20-41-07", 5, 23.4, 24.0),
    ("b0c9d2329ad1606b|2018-08-03--10-35-16", 16, 20.0, 21.0),
]
# A hover in light wind, hands off the sticks: log, seconds into the hover, seconds.
HOVER = ("Dec-8th-2025-01-22PM-Flight-Airdata.csv", 300.0, 90.0)


def quick(x, order, cut=CUT):
    """Integrated `order` times, without anything slower than the cut."""
    n = len(x)
    x = x - x.mean(0)
    f = np.maximum(np.fft.rfftfreq(2 * n, 1 / RATE), 1e-9)
    k = 1 / (1 + (cut / f) ** 6) / (1 + (f / 18) ** 12) * (2j * np.pi * f) ** (-order)
    k[0] = 0
    both = np.fft.rfft(np.concatenate([x, x[::-1]]), axis=0)
    return np.fft.irfft(both * (k if x.ndim == 1 else k[:, None]), 2 * n, axis=0)[:n]


def drive(folder, route, segment, start, seconds):
    """Right, forward and up in millimetres, pan, tilt and roll in degrees, from the sensors on the windscreen."""
    where = Path(folder) / route / str(segment) / "processed_log/IMU"
    data = {k: np.load(where / k, allow_pickle=False) for k in ("accelerometer/t", "accelerometer/value", "gyro/t", "gyro/value")}
    first = max(data["accelerometer/t"][0], data["gyro/t"][0])
    last = min(data["accelerometer/t"][-1], data["gyro/t"][-1])
    t = np.arange(first, last, 1 / RATE)
    push, turn = [np.stack([np.interp(t, data[k + "/t"], data[k + "/value"][:, c]) for c in range(3)], 1) for k in ("accelerometer", "gyro")]
    # The sensors sit forward, right, down, more or less. Gravity says how much more or less.
    down = push.mean(0)
    level, _ = Rotation.align_vectors([[0, 0, -1]], [down / np.linalg.norm(down)])
    push, turn = level.apply(push), np.degrees(level.apply(turn))
    roll, tilt, pan = quick(turn, 1).T
    push = push - push.mean(0)
    # A tilted sensor feels gravity as a push.
    ahead = push[:, 0] - 9.81 * np.radians(tilt)
    aside = push[:, 1] + 9.81 * np.radians(roll)
    six = np.stack([quick(aside, 2) * 1000, quick(ahead, 2, 0.8) * 1000, -quick(push[:, 2], 2) * 1000, pan, tilt, roll], 1)
    a = int(start * RATE)
    return six[a : a + int(seconds * RATE)]


def looped(parts, seconds):
    """End to end, and round to the start, with an equal-power fade so that the shake never dips."""
    n = int(seconds * RATE)
    u = np.linspace(0, 1, n)[:, None] * np.pi / 2
    out = [np.concatenate([np.sin(u) * p[:n] + np.cos(u) * parts[k - 1][-n:], p[n:-n]]) for k, p in enumerate(parts)]
    out = np.concatenate(out)
    return out - out.mean(0)


def hover(folder, name, start, seconds):
    """The same six for a drone nobody is steering, from its own idea of where it is. The gimbal takes the turning."""
    path = next(Path(folder).glob("*" + name))
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig")), skipinitialspace=True))
    rows = [{k.strip(): v for k, v in r.items() if k} for r in rows]
    col = lambda k: np.array([float(r[k] or "nan") for r in rows])
    t = col("time(millisecond)") / 1000
    sticks = sum(np.abs(np.nan_to_num(col(f"rc_{k}(percent)"))) for k in ("elevator", "aileron", "throttle", "rudder"))
    lat, lon, up = col("latitude"), col("longitude"), col("height_above_takeoff(feet)") * 0.3048
    free = (sticks < 1) & (up > 3) & np.isfinite(lat)
    edge = np.flatnonzero(np.diff(np.concatenate([[0], free.astype(int), [0]])))
    a, b = max(zip(edge[::2], edge[1::2]), key=lambda e: e[1] - e[0])
    good = np.concatenate([[True], np.diff(t[a:b]) > 0])
    t, lat, lon, up = [x[a:b][good] for x in (t, lat, lon, up)]
    at = np.arange(t[0], t[-1], 1 / RATE)
    metres = np.stack([(lon - lon[0]) * 111320 * np.cos(np.radians(lat[0])), (lat - lat[0]) * 111320, up], 1)
    x = np.stack([np.interp(at, t, metres[:, c]) for c in range(3)], 1) * 1000
    # Slower than a minute is the satellites, quicker than two seconds is the barometer.
    x = sosfiltfilt(butter(1, 0.02, "high", fs=RATE, output="sos"), x, axis=0)
    x = sosfiltfilt(butter(2, 0.5, "low", fs=RATE, output="sos"), x, axis=0)
    a = int(start * RATE)
    x = x[a : a + int(seconds * RATE)]
    return np.concatenate([x, np.zeros_like(x)], 1)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    street = looped([drive(folder, *s) for s in STREET], 1.5)
    air = looped([hover(folder, *HOVER)], 8.0)
    for name, six in (("street", street), ("hover", air)):
        speed = np.gradient(six, axis=0) * RATE
        print(name, f"{len(six) / RATE:.1f} s", "rms", six.std(0).round(3), "most", np.abs(six).max(0).round(3), "a second", speed.std(0).round(2))
    if len(sys.argv) > 2:
        np.savez(sys.argv[2], street=street, hover=air)
    out = '''/// A real car and a real drone: how far each strayed from a steady ride, in millimetres and degrees.
/// Made by tools/rides.py. Sources and licences: docs/recordings.md.
/// The street: comma2k19, Copyright (c) 2018 comma.ai, MIT licence, changed. The hover: Turbulence Dataset
/// (Zenodo 17988010), CC BY 4.0, changed.
///
/// comma2k19's licence, which covers `street_tape`:
/// MIT License
///
/// Copyright (c) 2018 comma.ai
///
/// Permission is hereby granted, free of charge, to any person obtaining a copy
/// of this software and associated documentation files (the "Software"), to deal
/// in the Software without restriction, including without limitation the rights
/// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
/// copies of the Software, and to permit persons to whom the Software is
/// furnished to do so, subject to the following conditions:
///
/// The above copyright notice and this permission notice shall be included in all
/// copies or substantial portions of the Software.
///
/// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
/// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
/// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
/// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
/// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
/// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
/// SOFTWARE.
namespace bloodgrip
'''
    out += written("street_tape", "A car on ordinary streets at 13 to 16 m/s, felt on the windscreen. comma2k19, MIT.", street, [])
    out += written("hover_tape", "A camera drone hovering in light wind. Only where it is: its gimbal keeps the lens still. CC BY 4.0.", air, [], 4.0)
    Path(__file__).resolve().parent.parent.joinpath("src/rides.blood").write_text(out)
