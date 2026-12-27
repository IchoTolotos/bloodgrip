# Where the shake comes from

Every step, breath and tremor of `.Shoulder`, `.Hip` and `.Stabilizer` is a recording of a real camera.
`src/recordings.blood` holds three loops, made by [`tools/recordings.py`](../tools/recordings.py):

| Loop | Source | Licence |
|---|---|---|
| Standing | `The Closeup` and `The Wedding`, camera motion tracked from film shots, [Camera Shakify](https://github.com/EatTheFuture/camera_shakify) by Ian Hubert and Nathan Vegdahl | CC0 |
| Walking | [TUM-VIE](https://cvg.cit.tum.de/data/datasets/visual-inertial-event-dataset), sensors on a camera rig held in the hands along corridors, 200 readings a second | CC BY 4.0 |
| Running | TUM-VIE, `running-easy` and `running-hard`, the same rig at a run | CC BY 4.0 |

TUM-VIE: S. Klenk, J. Chui, N. Demmel, D. Cremers, *TUM-VIE: The TUM Stereo Visual-Inertial Event Dataset*,
IROS 2021. Changed here: straight stretches cut out, position worked out from the accelerometer, everything
slower than 0.4 Hz removed, joined on matching feet and stored at 40 readings a second.

## What is measured and what is not

- **Measured:** the shape of every step, how unequal steps are, how position and turning go together, and how
  far a loose hand (`manner = .Rough`) turns the camera. Two tracked shots that are not in the loops check
  the sizes: Camera Shakify's run turns 0.94, 1.11 and 0.90 times as far as the running loop in pan, tilt and roll.
- **Speed:** the walks were recorded at 1.5 to 1.8 m/s and the runs at a mean of 4.0 to 4.5 m/s, worked out from the
  sensors, the stereo pictures and the motion capture at both ends. Slower shots turn the camera less: with the 0.35th
  power of the speed at a walk and the square root at a run, which is how published recordings of the trunk grow.
- **Measured on four shots:** how much steadier the ordinary hand walks. Turning from Camera Shakify's walk; the nod
  on each step also from three calm walks tracked in *The Tunnel* (2011) and an Al Jazeera report. Their lenses had to be guessed.
- **Judged:** how much steadier it runs, how much looser `.Rough` stands, being out of breath after a run, what a heavier camera changes, the stabilizer's share, and the blend from
  a walk to a run. The feet follow the ground covered, so the loops play faster or slower than they were shot.
- **Modelled, not recorded:** how the camera gives when the move starts, stops and turns, the slow drift of
  the walker off a perfect line, and every support that is not carried by a person.
