"""Simulation variables read from MSFS and their conversion to an aircraft state.

Names and units come from the MSFS SDK documentation ("Simulation Variables").
"""

from collections.abc import Sequence

from qfeel.model import AircraftState
from qfeel.simconnect import Variable

VARIABLES: tuple[Variable, ...] = (
    Variable("AIRSPEED INDICATED", "knots"),
    Variable("SIM ON GROUND", "bool"),
    Variable("GROUND VELOCITY", "knots"),
    Variable("STALL WARNING", "bool"),
    Variable("VERTICAL SPEED", "feet per minute"),
)


def state_from_values(values: Sequence[float]) -> AircraftState:
    """Build the aircraft state from values received in ``VARIABLES`` order."""
    if len(values) != len(VARIABLES):
        raise ValueError(f"expected {len(VARIABLES)} values, got {len(values)}")
    airspeed, on_ground, ground_speed, stall_warning, vertical_speed = values
    return AircraftState(
        indicated_airspeed_kt=airspeed,
        on_ground=on_ground >= 0.5,
        ground_speed_kt=ground_speed,
        stall_warning=stall_warning >= 0.5,
        vertical_speed_fpm=vertical_speed,
    )
