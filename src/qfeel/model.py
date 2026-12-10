"""Force model: turns the aircraft state into force commands for the joystick.

Pure module (no device, simulator or files). Every force is a fraction of the joystick's
maximum force, from 0 to 1. The physics behind each effect is described in
``docs/en/effects.md``.
"""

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


@dataclass(frozen=True, slots=True)
class Forces:
    """Force commands for one update; ``touchdown_jolt`` is 0 except at touchdown."""

    spring_pitch: float
    spring_roll: float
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

    def update(self, state: AircraftState, *, now_s: float) -> Forces:
        """Return the forces for ``state`` read at ``now_s`` (monotonic seconds)."""
        settings = self._settings
        spring = spring_strength(state.indicated_airspeed_kt, settings)
        rumble, rumble_period = taxi_rumble(state, settings)
        stalling = state.stall_warning and not state.on_ground
        forces = Forces(
            spring_pitch=spring,
            spring_roll=spring * settings.spring.roll_ratio,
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
