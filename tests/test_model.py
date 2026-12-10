import pytest

from qfeel.model import (
    LOAD_FACTOR_TIME_CONSTANT_S,
    TAXI_FAST_PERIOD_MS,
    TAXI_SLOW_PERIOD_MS,
    TRIM_CENTRE_RATE_PER_S,
    AircraftState,
    ForceModel,
    clamp,
    g_stiffening,
    smooth,
    spring_strength,
    taxi_rumble,
    touchdown_jolt,
    trim_centre,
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
    elevator_trim: float = 0.0,
    aileron_trim: float = 0.0,
    load_factor: float = 1.0,
) -> AircraftState:
    return AircraftState(
        airspeed,
        on_ground,
        ground_speed,
        stall_warning,
        vertical_speed,
        elevator_trim,
        aileron_trim,
        load_factor,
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
    forces = ForceModel(settings).update(
        state(airspeed=100, on_ground=False), now_s=0.0
    )
    assert forces.spring_roll == pytest.approx(
        forces.spring_pitch * settings.spring.roll_ratio
    )


def test_stall_buffet_only_in_flight(settings: Settings) -> None:
    model = ForceModel(settings)
    assert model.update(state(stall_warning=True), now_s=0.0).stall_buffet == 0
    airborne = model.update(
        state(airspeed=50, on_ground=False, stall_warning=True), now_s=1.0
    )
    assert airborne.stall_buffet == settings.stall.strength


def test_touchdown_fires_once_with_last_airborne_sink_rate(settings: Settings) -> None:
    model = ForceModel(settings)
    model.update(state(airspeed=70, on_ground=False, vertical_speed=-300), now_s=0.0)
    landing = model.update(state(airspeed=65, ground_speed=65), now_s=10.0)
    rolling = model.update(state(airspeed=60, ground_speed=60), now_s=10.1)
    assert landing.touchdown_jolt == pytest.approx(touchdown_jolt(300, settings))
    assert model.last_touchdown_rate_fpm() == -300
    assert rolling.touchdown_jolt == 0


def test_no_touchdown_without_sink_rate(settings: Settings) -> None:
    model = ForceModel(settings)
    model.update(state(airspeed=40, on_ground=False, vertical_speed=-20), now_s=0.0)
    assert (
        model.update(state(airspeed=40, ground_speed=40), now_s=10.0).touchdown_jolt
        == 0
    )


def test_quick_bounces_give_a_single_jolt(settings: Settings) -> None:
    # Recorded in MSFS 2024: after a firm landing the wheels leave and touch the ground
    # again every 0.3 to 0.5 s, which fired a dozen jolts in a few seconds.
    model = ForceModel(settings)
    model.update(state(airspeed=70, on_ground=False, vertical_speed=-480), now_s=0.0)
    first = model.update(state(airspeed=60, ground_speed=72), now_s=10.0)
    model.update(state(airspeed=59, on_ground=False, vertical_speed=-330), now_s=10.25)
    bounce = model.update(state(airspeed=58, ground_speed=70), now_s=10.6)
    assert first.touchdown_jolt > 0
    assert bounce.touchdown_jolt == 0


def test_bounce_after_a_long_hop_gives_a_new_jolt(settings: Settings) -> None:
    model = ForceModel(settings)
    model.update(state(airspeed=70, on_ground=False, vertical_speed=-480), now_s=0.0)
    model.update(state(airspeed=60, ground_speed=72), now_s=10.0)
    model.update(state(airspeed=59, on_ground=False, vertical_speed=-570), now_s=10.25)
    bounce = model.update(state(airspeed=55, ground_speed=66), now_s=14.0)
    assert bounce.touchdown_jolt == pytest.approx(touchdown_jolt(570, settings))


def test_no_touchdown_when_starting_on_the_ground(settings: Settings) -> None:
    forces = ForceModel(settings).update(state(vertical_speed=-500), now_s=0.0)
    assert forces.touchdown_jolt == 0


def test_trim_centre_follows_trim_within_its_travel() -> None:
    assert trim_centre(0.0, 0.4, invert=False) == 0
    assert trim_centre(0.5, 0.4, invert=False) == pytest.approx(0.2)
    assert trim_centre(-1.0, 0.4, invert=False) == pytest.approx(-0.4)
    assert trim_centre(1.3, 0.4, invert=False) == pytest.approx(0.4)


def test_trim_centre_can_be_reversed_or_disabled() -> None:
    assert trim_centre(0.5, 0.4, invert=True) == pytest.approx(-0.2)
    assert trim_centre(0.5, 0.0, invert=False) == 0


def test_nose_up_trim_moves_the_pitch_centre_aft(settings: Settings) -> None:
    model = ForceModel(settings)
    model.update(state(airspeed=100, on_ground=False), now_s=0.0)
    trimmed = state(airspeed=100, on_ground=False, elevator_trim=0.5, aileron_trim=-0.5)
    forces = model.update(trimmed, now_s=10.0)
    assert forces.centre_pitch == pytest.approx(0.5 * settings.trim.pitch_travel)
    assert forces.centre_roll == pytest.approx(-0.5 * settings.trim.roll_travel)


def test_trim_centre_moves_smoothly(settings: Settings) -> None:
    model = ForceModel(settings)
    full_trim = state(airspeed=100, on_ground=False, elevator_trim=1.0)
    first = model.update(full_trim, now_s=0.0)
    later = model.update(full_trim, now_s=0.1)
    assert first.centre_pitch == 0
    assert later.centre_pitch == pytest.approx(TRIM_CENTRE_RATE_PER_S * 0.1)


def test_no_stiffening_at_one_g(settings: Settings) -> None:
    assert g_stiffening(1.0, settings) == 0


def test_stiffening_grows_with_load_factor_both_ways(settings: Settings) -> None:
    per_g = settings.g_load.stiffness_per_g
    assert g_stiffening(3.0, settings) == pytest.approx(2 * per_g)
    assert g_stiffening(0.0, settings) == pytest.approx(per_g)


def test_smooth_reaches_63_percent_after_one_time_constant() -> None:
    assert smooth(1.0, 2.0, 0.0, 0.3) == 1.0
    assert smooth(1.0, 2.0, 0.3, 0.3) == pytest.approx(1.632, abs=1e-3)


def test_sustained_g_stiffens_only_the_pitch_spring(settings: Settings) -> None:
    model = ForceModel(settings)
    level = model.update(state(airspeed=100, on_ground=False), now_s=0.0)
    turning = state(airspeed=100, on_ground=False, load_factor=2.0)
    forces = level
    for step in range(1, 31):
        forces = model.update(turning, now_s=step * 0.1)
    expected = level.spring_pitch + settings.g_load.stiffness_per_g
    assert forces.spring_pitch == pytest.approx(expected, abs=1e-3)
    assert forces.spring_roll == level.spring_roll


def test_g_spike_barely_stiffens(settings: Settings) -> None:
    model = ForceModel(settings)
    level = model.update(state(airspeed=100, on_ground=False), now_s=0.0)
    spike = model.update(
        state(airspeed=100, on_ground=False, load_factor=3.0), now_s=0.033
    )
    full = 2 * settings.g_load.stiffness_per_g
    assert spike.spring_pitch - level.spring_pitch < full * 0.15
    assert LOAD_FACTOR_TIME_CONSTANT_S > 0.033


def test_pitch_spring_never_exceeds_full_force(settings: Settings) -> None:
    model = ForceModel(settings)
    pulling = state(airspeed=300, on_ground=False, load_factor=9.0)
    forces = model.update(pulling, now_s=0.0)
    for step in range(1, 30):
        forces = model.update(pulling, now_s=step * 0.1)
    assert forces.spring_pitch == 1.0
