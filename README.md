# BloodGrip

**Camera moves with weight, for [Bloodshot](https://github.com/anomalyco/bloodshot).** Written in Blood, made for agents.

![The same run three times: nobody holds the camera, Bloodshot's handheld drift, BloodGrip](docs/run.gif)

*The same run three times. Left: nobody holds the camera. Middle: Bloodshot's handheld drift. Right: BloodGrip.*

You say where the camera stands, what it looks at and when. BloodGrip works out the move, puts a body on it and reports in plain words what is wrong with it.

```blood
let shot = bloodgrip.Shot.on(.Shoulder)
shot.mark(-0.8, bloodgrip.v3(0.0, 1.55, 7.0), bloodgrip.v3(0.0, 1.4, 0.0))
shot.mark(3.4, bloodgrip.v3(0.9, 1.50, 2.2), bloodgrip.v3(0.0, 1.4, 0.0))
shot.pull(4.2, 5.0, bloodgrip.v3(-1.2, 1.4, -3.0))
let take = shot.take(0.0, 6.0)?
```

## Why

Bloodshot has the lens, the crane curve, impacts, tripod rumble and a handheld drift. The drift knows the time but not the move, so it looks the same standing still and running. In BloodGrip the steps and the swing come out of the move:

- **Real hands.** Every step, breath and tremor is a recording of a real camera: a film operator holding still, and somebody walking and running with a camera in both hands. The steps follow the ground the camera covers, so when it stops, so do they. [Where the recordings come from](docs/recordings.md), and what is judged rather than measured.
- **Real rides.** A car shakes with the recording of a real street and a drone drifts like a real one in light wind.
- **Weight** shows when the move starts, brakes and turns. `kg` makes it swing further and slower.
- **Every support gives in its own way.** A crane bounces as it settles, a car dives on the brakes, a Steadicam floats, a filming drone keeps its lens level and a racing drone banks.
- **The camera can change hands** in the middle of a shot, from a runner to a car to a crane to a drone, without a cut: `shot.pass(11.3, .Vehicle)`.
- **You can show the gear.** The operator, car, crane, drone, dolly or tripod stands where the take says it does, for a shot from behind the scenes. People walk, run and take stairs, their feet land on the steps you feel in the shake, wheels turn, and `take.footsteps()` gives the sound its times. Off unless you draw it.
- **A checker reads the move for you.** An agent cannot see a jerk in a still. BloodGrip says where it is and what caused it. For its own takes it tries a fix first and tells you the one that works.

```text
dolly 0.00 to 5.00 s at 60 fps. Fastest 5.13 m/s, 0.0°/s. The support cannot make this move.
FAULT 0.21 s  travel.acceleration 22.80 m/s², limit 4.50. Starts or brakes too hard. Put 2.8 s between the marks at 0.00 and 1.20 s instead of 1.20.
```

It checks cameras BloodGrip did not make, too, finds walls the camera goes through and says when a face leaves the frame.

## Install

You need a Bloodshot source checkout after its `./scripts/bloodshot setup`, and macOS or Linux.

```sh
./install.sh /path/to/bloodshot
cd /path/to/bloodshot
./scripts/bloodshot build bloodgrip     # a few minutes the first time
./target/bloodgrip --set take=shoulder --size 960x540 --scale 1 --backend ffmpeg -o target/shoulder.mp4
```

This adds one folder, `src/examples/studies/bloodgrip`, with the library and its rehearsal film. Nothing else in the checkout changes. Run it again to update; it never replaces a file you have edited. Then rebuild the films that use BloodGrip, because Bloodshot does not notice.

Made for Blood 0.0.23. Tested with Bloodshot `e5b9d61` (28 December 2026) on a Mac.

**Give your agent [skills/bloodgrip/SKILL.md](skills/bloodgrip/SKILL.md).** Your own films can call `bloodgrip.` without an import. [examples/first_shot.blood](examples/first_shot.blood) is a complete one to start from: a shoulder camera trails somebody round a corner, then a crane watches them leave.

## The rehearsal film

A hall and a street. Inside: `take=shoulder`, `run`, `steadicam`, `gimbal`, `dolly`, `crane`, `jib`, `drone`, `whip`. Outside: `car`, `hover`, `fpv`. Compare hands on the same move with `hand=bloodgrip`, `hand=none` and `hand=bloodshot`, Bloodshot's own drift. Try `take=shoulder kg=30`, `shake=2` or another `seed`, each with its own `--set`.

## Layout

| | |
|---|---|
| [src/shot.blood](src/shot.blood) | What you write |
| [src/course.blood](src/course.blood), [src/take.blood](src/take.blood) | The path, the head, focus and lens |
| [src/hand.blood](src/hand.blood), [src/support.blood](src/support.blood) | The body and the fifteen supports |
| [src/recordings.blood](src/recordings.blood), [src/rides.blood](src/rides.blood), [src/tape.blood](src/tape.blood) | Real cameras in real hands, a real street and a real hover, and how they are played back |
| [src/check.blood](src/check.blood), [src/joins.blood](src/joins.blood) | What can be wrong with a move |
| [src/advice.blood](src/advice.blood), [src/report.blood](src/report.blood) | The advice, tested before it is given |
| [bloodshot/bloodgrip](bloodshot/bloodgrip) | The bridge to `Camera3D`, the visible gear and the film |

The library is `std` only and runs without Bloodshot. To test it:

```sh
export BLOODSHOT=/path/to/bloodshot
source env.sh && "$BLOOD_BIN" test
```

## Where the numbers come from

The checker and the give of the shoulder and the hip come from a Blender camera kit made for a film. They match it to eight decimals, and the reference numbers are checked in. The shake comes from [real recordings](docs/recordings.md), and the tests hold it to their size, speed and irregularity. Cars, drones, gimbals and the Steadicam are [measured against real ones](docs/recordings.md) too. The dolly, slider, pedestal, jib and crane are tuned by eye. The limits are rehearsal limits for believable moves, not manufacturers' figures.

MIT licensed. The walking and running recordings are CC BY 4.0, from the [TUM-VIE dataset](https://cvg.cit.tum.de/data/datasets/visual-inertial-event-dataset): keep the credit in `src/recordings.blood` when you copy it. So is the hover in `src/rides.blood`, and the street next to it is MIT from [comma2k19](https://github.com/commaai/comma2k19): keep the credits there as well.
