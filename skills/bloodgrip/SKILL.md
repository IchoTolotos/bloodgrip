---
name: bloodgrip
description: Move a Bloodshot camera as if somebody carried it. Use for 3D camera moves with weight, handheld, following, dolly, crane, drone, orbit and whip shots, focus pulls, and to check any camera move for kinks and impossible speeds before rendering.
---

# BloodGrip

You say where the camera stands, what it looks at and when. BloodGrip works out the whole move once, puts a body on it and tells you in words what is wrong with it. You cannot see motion in a still, so **read the report before you render**.

Metres, seconds, degrees, all `f64`. The calls that return a Bloodshot camera take `f32` seconds. Y is up, the camera looks along -Z at pan 0. Positive pan turns right, so 90 looks along +X, and positive tilt looks up. Points carry straight over from a Bloodshot scene counted in metres (`bloodgrip.from_scene(p)`).

## A shot

```blood
priv fn walk_in() -> bloodgrip.Take fails { bloodgrip.Error } {
    let face = bloodgrip.v3(0.0, 1.5, 0.0)
    let shot = bloodgrip.Shot.on(.Shoulder)
    shot.mark(-0.8, bloodgrip.v3(0.0, 1.55, 7.0), face)      // when, where it stands, what it looks at
    shot.mark(3.4, bloodgrip.v3(0.9, 1.50, 2.2), face)
    shot.pull(4.2, 5.0, bloodgrip.v3(-1.2, 1.4, -3.0))       // focus, on its own time
    shot.take(0.0, 6.0)?                                // the part the film shows
}
```

Make the take once, in `main`, and keep it in the painter:

```blood
let take = walk_in()?
std.sys.Stdio.eprintln(take.check(60.0).text())
```

Catch `bloodgrip.Error { detail }` next to `bloodshot.Error`. In `draw`:

```blood
let t = bloodshot.secs(sample.t_ns)
let aspect = stage.canvas.w / stage.canvas.h
stage.scene3d.begin_shutter(take.camera(t, aspect), take.camera(t + stage.shutter_s, aspect), trace)
```

`examples/first_shot.blood` in the BloodGrip repository is a whole film of two shots to start from. `src/examples/studies/bloodgrip/main.blood` has twelve more moves.

**Several shots:** write every shot's marks in film time, `shot.take(9.0, 15.0)`, keep a list of takes, pick the one on screen by `t` in `draw`, and list the cuts in `Scene.cuts`. Outside its own time a take stands still.

## Choose what holds it

| Support | For | It gives by | Usual kg |
|---|---|---|---|
| `.Shoulder` | Following people, tension, being there | Breathing, footfalls, leaning into stops and turns | 9 |
| `.Hip` | Low, close, fast | The same with more sway | 9 |
| `.Stabilizer` | A Steadicam: long gliding follows and orbits | A slow float, hardly any step | 16 |
| `.Gimbal` | The same, light and modern | Level and quiet, only the walker's sway | 4 |
| `.Dolly` `.Slider` | A deliberate push or slide | A small nod on braking, faint track | 20, 6 |
| `.Crane` `.Jib` | Rising, revealing | Swinging on its arm, then bouncing as it settles | 20 |
| `.Head` | Pans from one spot | Drag, then a small catch | 20 |
| `.Drone` | Distance and height | A level lens, sliding on after braking, drifting 5 cm in a hover | 4 |
| `.Fpv` | Racing through gaps | Banks hard into every turn | 1 |
| `.Vehicle` | Car mounts | The street, nose down on the brakes | 20 |
| `.Pedestal` | Straight up or down | Almost nothing | 20 |
| `.Lock` `.Virtual` | Nothing should show | Nothing | |

A new shot has a 35 mm lens on 36 mm film at f/4: `shot.mm`, `shot.gate_mm`, `shot.stop` (0 keeps everything sharp).

## Recipes

- **Push in or walk up:** two marks. It builds, cruises and lands.
- **A path:** three or more marks make one curve through all of them without stopping. Put marks where the picture changes, not every second. Space them in time as they are spaced in distance, or it speeds up and slows down. If the camera starts or stops during the shot, give that stretch 1.5 times the time.
- **Back the way it came:** the camera stops at that mark by itself, then returns.
- **Moving when we cut in, still moving when we cut out:** give the first mark a time before the take, the last one a time after it. A move that starts and stops inside the shot looks like a machine; the report says `move.ends`.
- **Stop and go on:** `shot.hold(until)`, then the next mark. The last mark needs no hold.
- **Walk behind somebody:** `shot.trail(0.0, 8.0, bloodgrip.v3(0.5, 0.05, 2.6)) { t => face_at(t) }` stays 2.6 m behind and 0.5 m to their right, and comes round about a second after they turn. If they turn right back or step backwards, it goes right round them; `follow` stays put. `face_at` is your own function of time, in `f64`. A negative `z` leads them from in front.
- **Keep to one side of them:** `shot.follow(..)` takes the same, but its offset is in scene axes and never turns.
  Both soften a sudden start or stop. Add no marks or turns inside that stretch. If it ends before the take does, the camera rolls to a stop. In narrow places check with `touches`.
- **Car mount:** `.Vehicle` with `trail`, or with `follow` if the car goes straight. It stays bolted on through hard braking. The street is an ordinary one: `operator.tremor = 0.4` for a smooth road or a stabilised car rig, `4` for crawling over cobbles.
- **Steadicam float:** `operator.breath` sets it. `0.4` is nearly a gimbal, `1` a calm operator, `1.6` as much as a real five-minute take floats.
- **Racing drone:** `.Fpv` with marks left and right of the gaps, 2.5 s apart or more for an easy weave, 2 s for a hard one. Let it look far ahead. Leave `roll` alone, it banks by itself.
- **Hand the camera on without a cut:** write one shot with all its marks, start it on the first support and say who takes over when: `shot.pass(11.3, .Vehicle)`, `shot.pass(18.7, .Crane)`. The path runs on, the body changes within half a second, and the report judges each stretch by what carries it there. A new one brings its usual weight; `shot.pass_to(bloodgrip.Pass { at_s: 22.6, support: .Fpv, over_s: 0.7, operator: .. })` says otherwise. Go up and down on a crane with three or more marks, because a shot that changes hands has no `arm`. A `.Head` or `.Lock` may only take over once the camera stands. Slow down before a slow support takes over: a drone at 14 m/s cannot be given to a crane.
- **Position and aim apart:** `shot.stand(t, eye)` moves only the camera, `shot.look(t, point)` only the head.
- **Turn from one person to another:** `shot.pan(2.0, 3.6, point)`. Two `look`s would drag the aim through the empty space between them, or through the camera.
- **Whip, then move on:** `mark(0.0, here, a)`, `whip(1.5, 2.2, b, ..)`, `hold(4.6)`, `mark(9.0, there, b)`.
- **Whip:** `shot.whip(2.6, 3.2, point, bloodgrip.Landing {})`. It swings a hair past and settles for 0.5 s. Allow about 0.55 s for 60°, 0.85 s for 120° and 1.1 s for 180°. It turns the shorter way. If titles move along with it, set the film's `Scene.whips` to `take.scene_whips()`.
- **Crane or jib:** `shot.arm = .Some(pivot)`. Put the pivot where the crane stands, behind the camera, with every mark on the same side of it. A jib's marks must all be equally far from the pivot. `pivot.add(bloodgrip.heading(pan, tilt).scale(2.4))` places one. The slower the landing, the less they bounce.
- **Orbit:** any travelling support, `shot.arm = .Some(subject)`, and a mark at least every 120° round it.
- **Focus** stays on what the camera looks at until the first `pull`, then on that point. A whip or a pan takes focus along. `shot.focus_on_aim(from, to)` hands it back. Pull a beat after the camera settles.
- `shot.zoom(from, to, mm)`, `shot.roll(t, degrees)`. The horizon rolls between two `roll`s; positive drops the right edge.
- `shot.ease` is how much of a two-mark move goes into building up, 0.05 to 0.5. `shot.head_late_s = .Some(0.0)` lands head and feet together.

## How much body

`shot.operator` holds `shake` for everything, then `breath`, `steps`, `response` and `tremor`. Each runs from 0 to 4, with 1 as tuned.

- `kg = .Some(30.0)` is a heavy camera: it swings further and slower and trembles less. From a sixth of the usual to six times, but only 14 to 30 on a vehicle, 2.7 to 6 on a drone and 0.7 to 1.5 on a racing one.
- `manner = .Rough` for documentary and panic, on `.Shoulder` and `.Hip`: a small camera in both hands, exactly as recorded. The default `.Carried` is a film operator, about half as shaky.
- **Pace decides the shake.** A walk is 1.2 to 1.5 m/s, a jog 2.5, a run 4 to 5. A "run" between marks at 2.5 m/s looks like slow motion with a shaky hand, so space the marks: 4 s of running need 16 to 18 m. Put something close to the path, because things rushing past are what make it look fast.
- `step_m` is one stride, 0.70 m.
- `seed` is another take of the same move.
- **A phone:** `.Shoulder`, `mm = 26.0`, `stop = 0.0`, `kg = .Some(2.0)`, `manner = .Rough`.
- **A hit or an explosion** is Bloodshot's own: `take.camera(t, aspect).moved(hit.at(t.to_f64()))` with a `CameraImpulse`.

## Show the gear

For a shot from behind the scenes, `gear.blood` draws what carries a take: the operator, the Steadicam, the car, the crane, the drone, the dolly or the tripod, and the camera with its red lamp. It is never in the picture unless you draw it. The operator walks, runs and takes stairs like a person, and each foot lands on a step you feel in the shake. The car's wheels turn with the way it drives.

```blood
let gear = bloodgrip.Gear.build(mut geometry)?
gear.draw(mut stage.scene3d, take, t, t + stage.shutter_s.to_f64()) { p => 0.0 }   // the height of the ground under a point
```

Film it with a second take. In a shot that changes hands, each one stands where it gave the camera away. Never draw a take's gear in its own picture: the camera is inside it. To step out of the lens in the middle of a shot, use `draw_some` and leave out whoever has the camera until the view is half a metre away: `gear.draw_some(mut stage.scene3d, take, t, t1, ground) { k => k != has }`, counting from 0 in the order they get it. Move aside first and back second, so the housing never crosses the picture.

- **The ground:** give the real height of every step of a staircase, not a slope. The feet look for the treads.
- **People:** one picture shows up to six.
- **Footsteps for the sound:** `take.footsteps()` lists every one, with `at_s`, `left` and `running`. Put the sound of a shoe there and it lands on the shake.
- **More cars:** `gear.draw_car(mut stage.scene3d, open, close, bloodgrip.Traffic { tint: bloodshot.V3 { x: 0.4, y: 0.4, z: 0.4 }, from_m: a, to_m: b })` draws one that is not the camera car. `open` and `close` are where it stands when the shutter opens and closes, `from_m` and `to_m` how far it has driven by then, which turns the wheels. `lit: false` is a parked one.

## Read the report

```text
dolly 0.00 to 5.00 s at 60 fps. Fastest 5.13 m/s, 0.0°/s. The support cannot make this move.
FAULT 0.21 s  travel.acceleration 22.80 m/s², limit 4.50. Starts or brakes too hard. Put 2.8 s between the marks at 0.00 and 1.20 s instead of 1.20. Also travel.jolt, travel.kick, travel.speed.
```

- `FAULT`: this support could not do it. BloodGrip has tried the time it suggests, so do what each line says and check again. Or shorten the distance, or choose another support. Never raise a limit to hide it.
- `shake.` in front of a rule: the move is fine, the body on it is too strong.
- `LOOK`: allowed, but watch that moment. `kink` and `lurch` are abrupt changes, `dip` is a stop nobody asked for, `takes_back` is a pan that corrects itself, `path.straight` is a curve turning ruler-straight, `lens.jump` and `focus.jump` happen in one frame, `arm.swing` is a pivot in the wrong place, `whip.cut` is a whip you cut into.
- `report.is_clean()` belongs in a test. `report.json()` is for scripts.

Two more questions the report cannot answer alone. Add what they find with `report.insert(..)`:

```blood
report.insert(take.touches([bloodgrip.Solid { centre: bloodgrip.v3(1.3, 1.5, 3.9), half: bloodgrip.v3(0.2, 1.5, 0.2) }], 0.2))
report.insert(take.keeps(0.0, 6.0, 16.0 / 9.0, 0.9) { t => face_at(t) })
```

`touches` finds walls and pillars the camera goes through or passes closer than 0.2 m. Solids count from 1. `keeps(from, to, aspect, edge)` finds when a face leaves the picture or goes soft: an `edge` of 1 is the edge of the frame, 0.9 leaves some air. It can be meant, so it is a `LOOK`. `take.frame(t, point, aspect)` gives one point's place in the picture, -1 to 1.

## Check a camera BloodGrip did not make

```blood
let how = bloodgrip.Inspection { to_s: 4.0, fps: 60.0 }
let report = bloodgrip.inspect("orbit", how) { t => bloodgrip.pose_of(my_camera(t.to_f32()), 1.0) }?
```

The second argument of `pose_of` is how many metres one scene unit is. `take.camera_in(t, aspect, unit)` and `take.bare_camera_in(t, aspect, unit)` do the same the other way round. `Inspection` also takes `limits: bloodgrip.Support.Dolly.limits()` and `whips`, the stretches that are meant to be fast (`bloodgrip.Stretch { from_s: 1.0, to_s: 1.5 }`). Inspect one take at a time: a cut reads as a jump.

## Before you call it done

1. The report has no `FAULT`, and you can say why each `LOOK` is meant.
2. `keeps` agrees that faces stay in frame at the end of every move.
3. Render a short low-resolution clip and watch it moving. Compare with `take.bare_camera(t, aspect)`, the same move with nobody holding it.

After updating BloodGrip, rebuild every film that uses it with `./scripts/bloodshot build <film>`. Bloodshot does not notice by itself.
