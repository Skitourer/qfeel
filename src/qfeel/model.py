"""Force model: turns the aircraft state into force commands for the joystick.

Pure module (no device, simulator or files). Every force is a fraction of the joystick's
maximum force, from 0 to 1. The physics behind each effect is described in
``docs/en/effects.md``.
"""

import math
from dataclasses import dataclass

from qfeel.settings import Settings

# Below this ground speed the aircraft is considered stopped: avoids a faint rumble
# from the speed noise of a parked aircraft.
TAXI_MIN_SPEED_KT = 2.0
# Share of the full taxi rumble felt at the slowest speed, so that slow taxiing is
# still noticeable (chosen by feel on a SideWinder Force Feedback 2).
TAXI_MIN_SHARE = 0.25
# Rumble period from slow to full taxi speed: about 7 Hz to 25 Hz, like wheels rolling
# faster over joints and bumps (chosen by feel).
TAXI_SLOW_PERIOD_MS = 140
TAXI_FAST_PERIOD_MS = 40
# Sink rate above which ground contact counts as a touchdown, so that taxiing over
# bumps or settling on the ground gives no jolt.
TOUCHDOWN_MIN_SINK_FPM = 50.0
# Smallest jolt as a share of the strongest one: even a smooth landing is felt.
TOUCHDOWN_MIN_SHARE = 0.25
# Shortest time in the air before a ground contact counts as a new touchdown. After a
# firm landing MSFS 2024 reports the wheels leaving and touching the ground every 0.3
# to 0.5 s (recorded in a flight log); a real bounce stays airborne for seconds.
TOUCHDOWN_MIN_AIRBORNE_S = 1.0
# Fastest movement of the trimmed centre, in half-travels per second: trim in the
# simulator moves slowly anyway, this only smooths the jump when a flight loads with
# the trim already set (chosen by feel).
TRIM_CENTRE_RATE_PER_S = 0.5
# Time constant of the load factor filter: turbulence and touchdowns shake the load
# factor several times per second, which would make the stiffness jitter; a pull-up
# or a steep turn builds over a second or more (chosen by feel).
LOAD_FACTOR_TIME_CONSTANT_S = 0.3


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Limit ``value`` to the interval [low, high]."""
    return max(low, min(high, value))


@dataclass(frozen=True, slots=True)
class AircraftState:
    """Simulation variables used by the model (see ``telemetry.VARIABLES``)."""

    indicated_airspeed_kt: float
    on_ground: bool
    ground_speed_kt: float
    stall_warning: bool
    vertical_speed_fpm: float
    # Trim from -1 to 1: positive is nose up for the elevator, right wing down for the
    # ailerons.
    elevator_trim: float
    aileron_trim: float
    # Vertical load factor in G: 1 in level flight, 2 in a 60 degree level turn.
    load_factor: float


@dataclass(frozen=True, slots=True)
class Forces:
    """Force commands for one update; ``touchdown_jolt`` is 0 except at touchdown.

    Spring centres are fractions of the half-travel from the middle of the stick, from
    -1 to 1: positive is aft for pitch, right for roll.
    """

    spring_pitch: float
    spring_roll: float
    centre_pitch: float
    centre_roll: float
    stall_buffet: float
    taxi_rumble: float
    taxi_period_ms: int
    touchdown_jolt: float


def spring_strength(airspeed_kt: float, settings: Settings) -> float:
    """Centring force for an indicated airspeed.

    Aerodynamic hinge moments, hence stick forces with reversible flight controls,
    scale with dynamic pressure q = 1/2 rho V^2. Indicated airspeed is defined from q,
    so q is proportional to the indicated airspeed squared at any altitude.
    """
    spring = settings.spring
    pressure_share = clamp((max(airspeed_kt, 0.0) / spring.full_speed_kt) ** 2)
    return spring.minimum + (spring.maximum - spring.minimum) * pressure_share


def g_stiffening(load_factor: float, settings: Settings) -> float:
    """Pitch stiffness added by a load factor away from 1 G.

    With manual controls the elevator deflection, hence the stick force, needed to hold
    a load factor grows with it ("stick force per g"): pulling hard feels heavy, which
    keeps the pilot from over-stressing the aircraft. Pushing towards 0 G is loaded the
    same way.
    """
    return settings.g_load.stiffness_per_g * abs(load_factor - 1.0)


def smooth(
    previous: float, target: float, elapsed_s: float, time_constant_s: float
) -> float:
    """First-order low-pass filter: ``previous`` moved towards ``target``."""
    share = 1.0 - math.exp(-max(elapsed_s, 0.0) / time_constant_s)
    return previous + (target - previous) * share


def trim_centre(trim: float, travel: float, invert: bool) -> float:
    """Spring centre for a trim position, so the trimmed stick needs no held force.

    With reversible controls, trim (tab or spring) cancels the hinge moment at the
    trimmed elevator or aileron position: the stick rests there, not in the middle.
    """
    centre = clamp(trim, -1.0, 1.0) * travel
    return -centre if invert else centre


def move_towards(current: float, target: float, max_step: float) -> float:
    """``current`` moved towards ``target`` by at most ``max_step``."""
    return current + clamp(target - current, -max_step, max_step)


def taxi_rumble(state: AircraftState, settings: Settings) -> tuple[float, int]:
    """Ground rumble strength and period, stronger and faster with ground speed."""
    if not state.on_ground or state.ground_speed_kt <= TAXI_MIN_SPEED_KT:
        return 0.0, TAXI_SLOW_PERIOD_MS
    speed_share = clamp(state.ground_speed_kt / settings.taxi.full_speed_kt)
    strength = settings.taxi.strength * (
        TAXI_MIN_SHARE + (1 - TAXI_MIN_SHARE) * speed_share
    )
    period = (
        TAXI_SLOW_PERIOD_MS - (TAXI_SLOW_PERIOD_MS - TAXI_FAST_PERIOD_MS) * speed_share
    )
    return strength, round(period)


def touchdown_jolt(sink_rate_fpm: float, settings: Settings) -> float:
    """Jolt strength for a touchdown at ``sink_rate_fpm`` (positive when descending)."""
    share = clamp(sink_rate_fpm / settings.touchdown.full_rate_fpm, TOUCHDOWN_MIN_SHARE)
    return settings.touchdown.strength * share


class ForceModel:
    """Computes the forces of each update and remembers what touchdowns need."""

    def __init__(self, settings: Settings) -> None:
        """Start as if parked on the ground, so that no jolt fires on the first update."""
        self._settings = settings
        self._was_on_ground = True
        self._last_airborne_vertical_speed_fpm = 0.0
        self._airborne_since_s = 0.0
        self._centre_pitch = 0.0
        self._centre_roll = 0.0
        self._last_update_s: float | None = None
        self._load_factor = 1.0

    def update(self, state: AircraftState, *, now_s: float) -> Forces:
        """Return the forces for ``state`` read at ``now_s`` (monotonic seconds)."""
        settings = self._settings
        elapsed_s = 0.0 if self._last_update_s is None else now_s - self._last_update_s
        self._last_update_s = now_s
        spring = spring_strength(state.indicated_airspeed_kt, settings)
        self._load_factor = smooth(
            self._load_factor,
            state.load_factor,
            elapsed_s,
            LOAD_FACTOR_TIME_CONSTANT_S,
        )
        rumble, rumble_period = taxi_rumble(state, settings)
        stalling = state.stall_warning and not state.on_ground
        self._move_centres(state, elapsed_s)
        forces = Forces(
            spring_pitch=clamp(spring + g_stiffening(self._load_factor, settings)),
            spring_roll=spring * settings.spring.roll_ratio,
            centre_pitch=self._centre_pitch,
            centre_roll=self._centre_roll,
            stall_buffet=settings.stall.strength if stalling else 0.0,
            taxi_rumble=rumble,
            taxi_period_ms=rumble_period,
            touchdown_jolt=self._touchdown(state, now_s),
        )
        if self._was_on_ground and not state.on_ground:
            self._airborne_since_s = now_s
        self._was_on_ground = state.on_ground
        if not state.on_ground:
            self._last_airborne_vertical_speed_fpm = state.vertical_speed_fpm
        return forces

    def last_touchdown_rate_fpm(self) -> float:
        """Vertical speed of the last airborne update (negative when descending)."""
        return self._last_airborne_vertical_speed_fpm

    def _move_centres(self, state: AircraftState, elapsed_s: float) -> None:
        max_step = TRIM_CENTRE_RATE_PER_S * max(elapsed_s, 0.0)
        trim = self._settings.trim
        pitch = trim_centre(state.elevator_trim, trim.pitch_travel, trim.invert_pitch)
        roll = trim_centre(state.aileron_trim, trim.roll_travel, trim.invert_roll)
        self._centre_pitch = move_towards(self._centre_pitch, pitch, max_step)
        self._centre_roll = move_towards(self._centre_roll, roll, max_step)

    def _touchdown(self, state: AircraftState, now_s: float) -> float:
        # The vertical speed at contact is the last one read in the air: on the ground
        # the simulator already reports a sink rate close to zero.
        sink_rate = -self._last_airborne_vertical_speed_fpm
        just_landed = state.on_ground and not self._was_on_ground
        airborne_s = now_s - self._airborne_since_s
        if (
            just_landed
            and sink_rate > TOUCHDOWN_MIN_SINK_FPM
            and airborne_s >= TOUCHDOWN_MIN_AIRBORNE_S
        ):
            return touchdown_jolt(sink_rate, self._settings)
        return 0.0
