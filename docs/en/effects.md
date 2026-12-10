# Effects

How each force is computed from the aircraft state (`src/qfeel/model.py`). All forces
are fractions of the joystick's maximum force, then multiplied by the device gain.

## Simulation variables

| Variable (SimConnect) | Unit | Used for |
|---|---|---|
| `AIRSPEED INDICATED` | knots | centring |
| `SIM ON GROUND` | bool | taxi rumble, stall buffet, touchdown |
| `GROUND VELOCITY` | knots | taxi rumble |
| `STALL WARNING` | bool | stall buffet |
| `VERTICAL SPEED` | feet per minute | touchdown |
| `ELEVATOR TRIM PCT` | −1 to 1 (positive nose up) | trimmed centre |
| `AILERON TRIM PCT` | −1 to 1 (positive right) | trimmed centre |
| `G FORCE` | G | G stiffening |

They are requested at every simulation frame; qfeel updates forces `update_rate_hz`
times per second. Without data for more than one second (menus, loading screens,
pause), the stick only centres gently.

## Centring (spring)

Stick forces of aircraft with reversible (cable) controls come from aerodynamic hinge
moments, which scale with dynamic pressure q = ½ρV². Indicated airspeed is defined
from q, so q is proportional to the indicated airspeed squared at any altitude:

```
share  = min(1, (IAS / full_speed_kt)²)
spring = minimum + (maximum − minimum) × share
roll   = spring × roll_ratio
```

At half of `full_speed_kt`, the centring has covered a quarter of its range.

## G stiffening

With manual controls, holding a load factor takes elevator deflection, hence stick
force, that grows with it ("stick force per g"): pulling hard feels heavy, which keeps
the pilot from over-stressing the aircraft. The pitch centring grows with the load
factor away from 1 G, both when pulling and when pushing towards 0 G:

```
pitch spring = min(1, spring + stiffness_per_g × |n − 1|)
```

The load factor n is filtered (time constant 0.3 s), so turbulence and touchdowns do
not make the stiffness jitter while a steep turn or a pull-up is felt within a second.
Roll centring is unchanged.

## Trimmed centre

With reversible controls, trim cancels the hinge moment at the trimmed elevator or
aileron position: the stick rests there instead of in the middle, and a trimmed
aircraft needs no held force. The spring centre follows the trim:

```
centre = trim × travel        (travel: pitch_travel or roll_travel)
```

The centre is a fraction of the half-travel from the middle: positive is aft for pitch
(nose-up trim), right for roll. It moves at most half a half-travel per second, so
loading a flight with the trim already set does not jerk the stick. `invert_pitch` and
`invert_roll` reverse a direction; a travel of 0 keeps the centre in the middle, for
aircraft whose controls do not move with trim (most airliners).

## Damping

A constant damper: resistance proportional to how fast the stick moves.

## Stall buffet

A sine vibration along the pitch axis, `stall.strength` at `stall.period_ms`, while the
simulator's stall warning is on and the aircraft is airborne. The aircraft defines when
its warning sounds, so the buffet starts at the right angle of attack on every aircraft.

## Taxi rumble

On the ground above 2 kt, a sine vibration that gets stronger and faster with ground
speed, like wheels rolling faster over joints:

```
share    = min(1, ground speed / taxi.full_speed_kt)
strength = taxi.strength × (0.25 + 0.75 × share)
period   = 140 ms − 100 ms × share        (≈ 7 Hz to 25 Hz)
```

## Touchdown jolt

When the aircraft goes from airborne to on the ground with a sink rate above 50 ft/min,
a 120 ms forward push. The sink rate is the last one read in the air (on the ground
the simulator already reports almost zero):

```
strength = touchdown.strength × max(0.25, min(1, sink rate / full_rate_fpm))
```

A contact counts only after at least 1 s in the air: a bounce gives a new jolt, but
the quick wheel contacts that MSFS reports every 0.3 to 0.5 s after a firm landing do
not.

## Coexistence with MSFS

MSFS resets the joystick's force feedback when it starts and when a flight loads; the
effects then stop silently and the stick's own centring comes back. Once per second
qfeel checks that its effects still run and restarts them otherwise
([ADR 0003](adr/0003-sdl2-haptics.md), [ADR 0007](adr/0007-own-directinput-binding.md)).
