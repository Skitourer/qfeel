import pytest

from qfeel.model import (
    TAXI_FAST_PERIOD_MS,
    TAXI_SLOW_PERIOD_MS,
    AircraftState,
    ForceModel,
    clamp,
    spring_strength,
    taxi_rumble,
    touchdown_jolt,
)
from qfeel.settings import Settings, load_settings


@pytest.fixture
def settings() -> Settings:
    return load_settings(None)


def state(
    airspeed: float = 0.0,
    on_ground: bool = True,
    ground_speed: float = 0.0,
    stall_warning: bool = False,
    vertical_speed: float = 0.0,
) -> AircraftState:
    return AircraftState(
        airspeed, on_ground, ground_speed, stall_warning, vertical_speed
    )


def test_clamp_limits_both_ends() -> None:
    assert clamp(-1) == 0
    assert clamp(2) == 1
    assert clamp(0.5) == 0.5
    assert clamp(0.1, 0.25) == 0.25


def test_spring_is_minimum_when_stopped(settings: Settings) -> None:
    assert spring_strength(0, settings) == settings.spring.minimum


def test_spring_is_maximum_at_and_beyond_full_speed(settings: Settings) -> None:
    full = settings.spring.full_speed_kt
    assert spring_strength(full, settings) == pytest.approx(settings.spring.maximum)
    assert spring_strength(full * 2, settings) == pytest.approx(settings.spring.maximum)


def test_spring_grows_with_dynamic_pressure(settings: Settings) -> None:
    # Half the full speed gives a quarter of the pressure, so a quarter of the range.
    spring = settings.spring
    expected = spring.minimum + (spring.maximum - spring.minimum) / 4
    assert spring_strength(spring.full_speed_kt / 2, settings) == pytest.approx(
        expected
    )


def test_spring_ignores_negative_airspeed(settings: Settings) -> None:
    assert spring_strength(-20, settings) == settings.spring.minimum


def test_no_rumble_when_airborne_or_stopped(settings: Settings) -> None:
    assert taxi_rumble(state(on_ground=False, ground_speed=50), settings)[0] == 0
    assert taxi_rumble(state(ground_speed=1), settings)[0] == 0


def test_rumble_grows_stronger_and_faster_with_speed(settings: Settings) -> None:
    slow_strength, slow_period = taxi_rumble(state(ground_speed=5), settings)
    fast_strength, fast_period = taxi_rumble(
        state(ground_speed=settings.taxi.full_speed_kt * 2), settings
    )
    assert 0 < slow_strength < fast_strength == pytest.approx(settings.taxi.strength)
    assert TAXI_FAST_PERIOD_MS == fast_period < slow_period <= TAXI_SLOW_PERIOD_MS


def test_touchdown_jolt_scales_with_sink_rate(settings: Settings) -> None:
    full_rate = settings.touchdown.full_rate_fpm
    assert touchdown_jolt(full_rate, settings) == settings.touchdown.strength
    assert touchdown_jolt(full_rate / 2, settings) == settings.touchdown.strength / 2
    # Even a very soft landing gives a quarter of the strongest jolt.
    assert touchdown_jolt(1, settings) == settings.touchdown.strength / 4


def test_roll_spring_is_lighter_than_pitch(settings: Settings) -> None:
    forces = ForceModel(settings).update(state(airspeed=100, on_ground=False))
    assert forces.spring_roll == pytest.approx(
        forces.spring_pitch * settings.spring.roll_ratio
    )


def test_stall_buffet_only_in_flight(settings: Settings) -> None:
    model = ForceModel(settings)
    assert model.update(state(stall_warning=True)).stall_buffet == 0
    airborne = model.update(state(airspeed=50, on_ground=False, stall_warning=True))
    assert airborne.stall_buffet == settings.stall.strength


def test_touchdown_fires_once_with_last_airborne_sink_rate(settings: Settings) -> None:
    model = ForceModel(settings)
    model.update(state(airspeed=70, on_ground=False, vertical_speed=-300))
    landing = model.update(state(airspeed=65, ground_speed=65))
    rolling = model.update(state(airspeed=60, ground_speed=60))
    assert landing.touchdown_jolt == pytest.approx(touchdown_jolt(300, settings))
    assert model.last_touchdown_rate_fpm() == -300
    assert rolling.touchdown_jolt == 0


def test_no_touchdown_without_sink_rate(settings: Settings) -> None:
    model = ForceModel(settings)
    model.update(state(airspeed=40, on_ground=False, vertical_speed=-20))
    assert model.update(state(airspeed=40, ground_speed=40)).touchdown_jolt == 0


def test_no_touchdown_when_starting_on_the_ground(settings: Settings) -> None:
    assert ForceModel(settings).update(state(vertical_speed=-500)).touchdown_jolt == 0
