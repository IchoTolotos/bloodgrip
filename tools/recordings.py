#!/usr/bin/env python3
"""Builds src/recordings.blood: how a real camera moves in the hands of somebody standing, walking and running.

    pip install numpy scipy
    python3 tools/recordings.py <folder>

The folder holds `<sequence>/imu_data.txt` from the TUM-VIE dataset (each sequence's vi_gt_data archive) and
Camera Shakify's `shake_data.py`, which is only read, never run. Sources and licences: docs/recordings.md.
"""
import ast
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, filtfilt, find_peaks, hilbert, welch
from scipy.spatial.transform import Rotation

RATE = 100.0  # working rate
KEPT = 40.0  # stored rate
CUT = 0.4  # Hz. Slower than this is where somebody meant to go, which is the shot's business.
WALKS = ["office-maze", "floor2-dark"]
RUNS = ["running-easy", "running-hard"]
# Printable, and nothing Blood reads as an escape or a value.
DIGITS = [chr(c) for c in range(37, 127) if c not in (92, 96)]


def smooth(x, hz, rate=RATE):
    return filtfilt(*butter(2, hz / (rate / 2)), x, axis=0)


def read_imu(path):
    """Seconds, turn rate and push at 200 Hz, in the camera's own right, up and back."""
    rows = [l.split()[:7] for l in open(path) if l.strip() and not l.startswith("#")]
    d = np.array(rows, float)
    t = (d[:, 0] - d[0, 0]) * 1e-6
    at = np.arange(0, t[-1], 1 / 200.0)
    d = np.stack([np.interp(at, t, d[:, k]) for k in range(1, 7)], 1)
    # From T_imu_cam in the dataset's camera calibration: right is -y, up is +x, back is +z.
    turn = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
    return at, d[:, :3] @ turn.T, d[:, 3:] @ turn.T


def attitude(gyro, push):
    """Which way the camera points, from the gyroscope, kept level by gravity."""
    dt = 1 / 200.0
    q, _ = Rotation.align_vectors([[0, 1, 0]], [push[:200].mean(0)])
    slow = smooth(push, 0.15, 200.0)
    out = []
    for i in range(len(gyro)):
        down = q.apply(slow[i])
        lean = np.cross(down / np.linalg.norm(down), [0, 1, 0])
        q = Rotation.from_rotvec((q.apply(gyro[i]) + 0.15 * lean) * dt) * q
        out.append(q.as_quat())
    return Rotation.from_quat(out)


def recording(path):
    """Right, forward and up in millimetres, pan, tilt and roll in degrees, without the slow path."""
    at, gyro, push = read_imu(path)
    q = attitude(gyro, push)
    ahead, side = q.apply([0, 0, -1.0]), q.apply([1.0, 0, 0])
    pan = np.unwrap(np.arctan2(ahead[:, 0], -ahead[:, 2]))
    tilt = np.arcsin(np.clip(ahead[:, 1], -1, 1))
    level = np.stack([np.cos(pan), 0 * pan, np.sin(pan)], 1)
    roll = -np.arctan2((side * np.cross(level, ahead)).sum(1), (side * level).sum(1))
    force = q.apply(push) - [0, 9.81, 0]
    n = len(at)
    f = np.fft.rfftfreq(2 * n, 1 / 200.0)
    keep = 1 / (1 + (CUT / np.maximum(f, 1e-9)) ** 6)

    def quick(x, twice=False):
        x = x - x.mean(0)
        k = keep * (-1 / (2 * np.pi * np.maximum(f, 1e-9)) ** 2 if twice else 1)
        k[0] = 0
        spectrum = np.fft.rfft(np.concatenate([x, x[::-1]]), axis=0)
        return np.fft.irfft(spectrum * k.reshape(-1, *[1] * (x.ndim - 1)), 2 * n, axis=0)[:n]

    where = quick(force, twice=True) * 1000
    c, s = np.cos(smooth(pan, CUT, 200.0)), np.sin(smooth(pan, CUT, 200.0))
    six = np.stack([where[:, 0] * c + where[:, 2] * s, where[:, 0] * s - where[:, 2] * c, where[:, 1],
                    *[np.degrees(quick(x)) for x in (pan, tilt, roll)]], 1)
    return six[::2], np.degrees(pan)[::2], np.degrees(tilt)[::2], force[::2, 1]


def stretches(rec, push_least, hz_least, hz_most):
    """Where they went straight at one pace: (first, last, step rate)."""
    six, pan, tilt, up = rec
    turning = np.abs(np.gradient(smooth(pan, 0.25))) * RATE
    effort = np.sqrt(np.convolve(up**2, np.ones(200) / 200, "same"))
    ok = np.concatenate([[False], (turning < 14) & (np.abs(smooth(tilt, 0.25)) < 14) & (effort > push_least), [False]])
    edge = np.flatnonzero(np.diff(ok.astype(int)))
    out = []
    for a, b in zip(edge[::2], edge[1::2]):
        if b - a < 3.0 * RATE:
            continue
        f, p = welch(up[a:b], RATE, nperseg=min(500, b - a), nfft=4000)
        m = (f > 1.5) & (f < 4.2)
        hz = f[m][p[m].argmax()]
        # Somebody who throws the camera about, or turns into a door, is not framing a shot.
        if hz_least < hz < hz_most and six[a:b, 3:].std(0).max() < 2.6:
            out.append((a, b, hz))
    return out


def contacts(up, a, b, hz):
    """Sample numbers of each footfall in a stretch, from the phase of its bounce."""
    lo, hi = max(0, a - 200), min(len(up), b + 200)
    y = filtfilt(*butter(2, [0.65 * hz / 50, 1.4 * hz / 50], "band"), up[lo:hi])
    phase = np.unwrap(np.angle(hilbert(y))) / (2 * np.pi)
    phase = np.maximum.accumulate(phase + 1e-6 * np.arange(len(phase)))
    whole = np.arange(np.ceil(phase[a - lo]), phase[min(b - lo, len(phase) - 1)])
    return lo + np.interp(whole, phase, np.arange(len(phase)))


def strides(six, feet):
    """One averaged stride, two footfalls long, to tell left from right."""
    u = np.linspace(0, 2, 40, endpoint=False)
    k = range(0, len(feet) - 2, 2)
    return np.mean([[np.interp(np.interp(u, [0, 1, 2], feet[i:i + 3]), np.arange(len(six)), six[:, c]) for c in (0, 3, 5)] for i in k], 0)


def joined(pieces):
    """One loop out of straight stretches, joined on the same foot with a stride's crossfade."""
    first = None
    parts = []
    for six, feet in pieces:
        if first is None:
            first = strides(six, feet)
        else:
            # Whichever foot makes this stretch sway like the first one.
            fit = [sum(np.corrcoef(first[c], strides(six, feet[o:])[c])[0, 1] for c in range(3)) for o in (0, 1)]
            feet = feet[int(np.argmax(fit)):]
        feet = feet[: len(feet) - (len(feet) - 1) % 2]  # whole strides
        parts.append((six, feet))
    out, marks, clock = [], [], 0.0
    for p, (six, feet) in enumerate(parts):
        before, old = parts[p - 1]
        n0 = len(old)
        # The last stride of the stretch before fades into the first stride of this one.
        for i in range(len(feet) - 3 if len(feet) > 3 else 0):
            length = int(round(feet[i + 1] - feet[i]))
            marks.append(clock)
            for j in range(length):
                u = j / length
                q = np.array([np.interp(feet[i] + u * (feet[i + 1] - feet[i]), np.arange(len(six)), six[:, c]) for c in range(6)])
                if i < 2:
                    w = (i + u) / 2
                    w = w * w * (3 - 2 * w)
                    k = n0 - 3 + i
                    r = np.array([np.interp(old[k] + u * (old[k + 1] - old[k]), np.arange(len(before)), before[:, c]) for c in range(6)])
                    q = w * q + (1 - w) * r
                out.append(q)
            clock += length
    return np.array(out), np.array(marks + [clock])


def standing(path):
    """Tracked shots of somebody holding still, joined into a loop."""
    text = Path(path).read_text()
    shots = ast.literal_eval(text[text.index("{"): text.rindex("}") + 1])
    parts = []
    for name in ("THE_CLOSEUP", "THE_WEDDING"):
        _, fps, curves = shots[name]
        x = {k: np.array([v for _, v in c]) for k, c in curves.items()}
        # Blender's camera: x right, y up, z back; it turns about the same axes, left and anticlockwise positive.
        six = np.stack([x["location", 0] * 1000, -x["location", 2] * 1000, x["location", 1] * 1000,
                        *[k * np.degrees(x["rotation_euler", c]) for c, k in ((1, -1), (0, 1), (2, -1))]], 1)
        at = np.arange(0, (len(six) - 1) / fps, 1 / RATE)
        six = np.stack([np.interp(at, np.arange(len(six)) / fps, six[:, c]) for c in range(6)], 1)
        six = smooth(six, 9.0)
        parts.append(six - np.linspace(six[0], six[-1], len(six)))
    fade = int(1.5 * RATE)
    w = np.linspace(0, 1, fade)[:, None]
    w = w * w * (3 - 2 * w)
    out = [np.concatenate([w * p[:fade] + (1 - w) * parts[i - 1][-fade:], p[fade:-fade]]) for i, p in enumerate(parts)]
    out = np.concatenate(out)
    return out - out.mean(0)


def written(name, note, six, marks, kept_rate=KEPT):
    n = int(round(len(six) * kept_rate / RATE))
    ring = np.concatenate([six, six[:1]])
    kept = np.stack([np.interp(np.arange(n) * len(six) / n, np.arange(len(ring)), ring[:, c]) for c in range(6)], 1)
    kept -= kept.mean(0)
    size = np.maximum(np.abs(kept).max(0), 1e-9)
    top = len(DIGITS) ** 2 - 1
    code = np.round((kept / size + 1) / 2 * top).astype(int)
    lines = ["".join(DIGITS[v // len(DIGITS)] + DIGITS[v % len(DIGITS)] for v in row) for row in code]
    text = "\n".join('        "' + "".join(lines[i:i + 10]) + '"' for i in range(0, n, 10))
    feet = ", ".join(f"{m / RATE:.2f}" for m in marks)
    return f"""
/// {note}
priv fn {name}() -> Tape {{
    tape_of({len(six) / RATE:.4f}, [{", ".join(f"{s:.4f}" for s in size)}], [{feet}], [
{text}
    ])
}}
"""


def gather(folder, names, *limits):
    pieces = []
    for name in names:
        if not (folder / name / "imu_data.txt").exists():
            print("missing", name)
            continue
        rec = recording(folder / name / "imu_data.txt")
        for a, b, hz in stretches(rec, *limits):
            feet = contacts(rec[3], a, b, hz)
            gap = np.diff(feet) * hz / RATE
            print(f"  {name} {a / RATE:.1f}-{b / RATE:.1f} s  {hz:.2f} steps/s  {len(feet)} feet, {gap.min():.2f}-{gap.max():.2f}  turn rms {rec[0][a:b, 3:].std(0).round(2)}  travel rms {rec[0][a:b, :3].std(0).round(1)}")
            if len(feet) >= 7 and gap.min() > 0.5 and gap.max() < 1.7:
                pieces.append((rec[0], feet))
    return pieces


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    walk = joined(gather(folder, WALKS, 0.6, 1.6, 2.6))
    run = joined(gather(folder, RUNS, 1.2, 2.7, 4.2))
    stand = standing(folder / "shake_data.py")
    for name, six in (("walk", walk[0]), ("run", run[0]), ("stand", stand)):
        print(name, f"{len(six) / RATE:.1f} s", six.std(0).round(2))
    if len(sys.argv) > 2:
        np.savez(sys.argv[2], walk=walk[0], walk_feet=walk[1], run=run[0], run_feet=run[1], stand=stand)
    out = '''/// Real cameras in real hands: how far each one strayed from the path it was meant to take, in millimetres
/// and degrees. Made by tools/recordings.py. Sources and licences: docs/recordings.md.
/// Walking and running: TUM-VIE by S. Klenk, J. Chui, N. Demmel and D. Cremers, CC BY 4.0, changed. Standing:
/// Camera Shakify by Ian Hubert and Nathan Vegdahl, CC0.
namespace bloodgrip
'''
    out += written("standing_tape", "Two tracked film shots of an operator holding still. Camera Shakify, CC0.", stand, [])
    out += written("walking_tape", f"{len(walk[1]) - 1} steps along corridors with a camera in both hands. TUM-VIE, CC BY 4.0.", *walk)
    out += written("running_tape", f"{len(run[1]) - 1} steps at a run with the same camera. TUM-VIE, CC BY 4.0.", *run)
    Path(__file__).resolve().parent.parent.joinpath("src/recordings.blood").write_text(out)
