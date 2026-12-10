"""Demo flight without the simulator: taxi, take-off, stall, landing.

Lets users feel every effect and check their settings with MSFS closed.
"""

from collections.abc import Callable
from dataclasses import dataclass

from qfeel.model import AircraftState


@dataclass(frozen=True, slots=True)
class Phase:
    """A demo phase: its name, its duration and the state at each moment."""

    name: str
    duration_s: float
    state_at: Callable[[float], AircraftState]


def _state(
    airspeed: float,
    on_ground: bool,
    ground_speed: float,
    stall_warning: bool = False,
    vertical_speed: float = 0.0,
    elevator_trim: float = 0.0,
    load_factor: float = 1.0,
) -> AircraftState:
    return AircraftState(
        indicated_airspeed_kt=airspeed,
        on_ground=on_ground,
        ground_speed_kt=ground_speed,
        stall_warning=stall_warning,
        vertical_speed_fpm=vertical_speed,
        elevator_trim=elevator_trim,
        aileron_trim=0.0,
        load_factor=load_factor,
    )


PHASES: tuple[Phase, ...] = (
    Phase("Parked", 3, lambda t: _state(0, True, 0)),
    Phase("Taxi", 5, lambda t: _state(0, True, 15)),
    Phase("Take-off roll", 8, lambda t: _state(t * 12, True, t * 12)),
    Phase("Climb at 100 kt", 5, lambda t: _state(100, False, 100, vertical_speed=700)),
    Phase("Cruise at 140 kt", 5, lambda t: _state(140, False, 140)),
    Phase(
        "Steep turn at 2 G: the pitch centring stiffens",
        5,
        lambda t: _state(140, False, 140, load_factor=2.0),
    ),
    Phase(
        "Cruise, trimmed nose up: the stick settles aft",
        6,
        lambda t: _state(140, False, 140, elevator_trim=0.8),
    ),
    Phase(
        "Slowing down",
        6,
        lambda t: _state(140 - t * 15, False, 100, vertical_speed=-100),
    ),
    Phase(
        "Stall",
        4,
        lambda t: _state(48, False, 50, stall_warning=True, vertical_speed=-900),
    ),
    Phase("Approach", 5, lambda t: _state(70, False, 70, vertical_speed=-400)),
    Phase(
        "Touchdown and roll-out", 4, lambda t: _state(60 - t * 10, True, 60 - t * 10)
    ),
    Phase("Parked", 2, lambda t: _state(0, True, 0)),
)
