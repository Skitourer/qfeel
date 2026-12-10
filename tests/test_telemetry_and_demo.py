import itertools

import pytest

from qfeel import demo
from qfeel.model import AircraftState
from qfeel.telemetry import VARIABLES, state_from_values


def test_values_become_a_state() -> None:
    values = [95.0, 0.0, 101.0, 1.0, -250.0, 0.25, -0.1, 1.4]
    assert state_from_values(values) == AircraftState(
        indicated_airspeed_kt=95.0,
        on_ground=False,
        ground_speed_kt=101.0,
        stall_warning=True,
        vertical_speed_fpm=-250.0,
        elevator_trim=0.25,
        aileron_trim=-0.1,
        load_factor=1.4,
    )


def test_wrong_number_of_values_is_rejected() -> None:
    with pytest.raises(ValueError, match=f"expected {len(VARIABLES)} values"):
        state_from_values([1.0, 2.0])


def test_demo_covers_every_effect() -> None:
    states = [
        phase.state_at(moment * phase.duration_s / 4)
        for phase in demo.PHASES
        for moment in range(5)
    ]
    assert any(s.on_ground and s.ground_speed_kt > 2 for s in states)
    assert any(s.stall_warning and not s.on_ground for s in states)
    assert max(s.indicated_airspeed_kt for s in states) >= 140
    assert any(s.elevator_trim > 0 and not s.on_ground for s in states)
    assert any(s.load_factor > 1.5 and not s.on_ground for s in states)
    assert any(not a.on_ground and b.on_ground for a, b in itertools.pairwise(states))
