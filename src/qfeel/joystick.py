"""Force-feedback joystick driven through SDL2 haptics (DirectInput on Windows, ADR 0003).

Hardware adapter: tested by hand with ``qfeel --demo``, not by unit tests.
"""

# PySDL2 is a ctypes binding without type information: its members are unknown to
# pyright, so these reports are off in this module only.
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportMissingTypeStubs=false, reportAttributeAccessIssue=false

import ctypes
import logging
import time
import warnings
from dataclasses import dataclass, field

from qfeel.model import Forces, clamp
from qfeel.settings import Settings

with warnings.catch_warnings():
    # pysdl2-dll announces which SDL2 binaries it loads; not useful to users.
    warnings.filterwarnings("ignore", message="Using SDL2 binaries")
    import sdl2

LOG = logging.getLogger(__name__)

FULL_SCALE = 32767
INFINITE = sdl2.SDL_HAPTIC_INFINITY
# Effects are checked once per second: often enough to restore them quickly after the
# simulator resets the device, rarely enough to cost nothing.
WATCHDOG_INTERVAL_S = 1.0
TOUCHDOWN_JOLT_MS = 120
# A finished one-shot effect is destroyed a little after its end, to free its slot.
ONE_SHOT_GRACE_S = 0.5
# Smallest change worth sending to the device (fraction of full force).
FORCE_STEP = 0.01
PERIOD_STEP_MS = 5


class DeviceError(RuntimeError):
    """No usable force-feedback joystick, or the device refused an effect."""


@dataclass
class _Effect:
    """A running effect: its SDL id and the structure last sent to the device."""

    effect_id: int
    data: sdl2.SDL_HapticEffect


@dataclass
class _Sent:
    """Last values sent, so that only changes reach the device."""

    values: dict[str, float] = field(default_factory=dict[str, float])

    def changed(self, key: str, value: float, step: float) -> bool:
        previous = self.values.get(key)
        if previous is not None and abs(previous - value) < step:
            return False
        self.values[key] = value
        return True


class Joystick:
    """The force-feedback joystick and its permanent effects."""

    def __init__(self, settings: Settings) -> None:
        """Open the preferred joystick (or the first force-feedback one) and start effects."""
        if sdl2.SDL_Init(sdl2.SDL_INIT_JOYSTICK | sdl2.SDL_INIT_HAPTIC) != 0:
            raise DeviceError(f"SDL_Init: {_sdl_error()}")
        self._settings = settings
        self._joystick = _open_joystick(
            settings.device.vendor_id, settings.device.product_id
        )
        self._haptic = sdl2.SDL_HapticOpenFromJoystick(self._joystick)
        if not self._haptic:
            raise DeviceError(
                f"cannot open force feedback: {_sdl_error()} "
                "(another program may be using it)"
            )
        self._take_control()
        self._sent = _Sent()
        self._one_shots: list[tuple[float, int]] = []
        self._next_check = 0.0
        self._spring = self._start(_condition(sdl2.SDL_HAPTIC_SPRING, 0.0, 0.0))
        damper = settings.damper.strength
        self._damper = self._start(_condition(sdl2.SDL_HAPTIC_DAMPER, damper, damper))
        self._stall = self._start(_sine(settings.stall.period_ms))
        self._taxi = self._start(_sine(100))
        self.relax()

    def apply(self, forces: Forces) -> None:
        """Send the forces of one update."""
        self._set_spring(
            forces.spring_pitch,
            forces.spring_roll,
            forces.centre_pitch,
            forces.centre_roll,
        )
        self._set_vibration(self._stall, "stall", forces.stall_buffet)
        self._set_vibration(
            self._taxi, "taxi", forces.taxi_rumble, forces.taxi_period_ms
        )
        if forces.touchdown_jolt > 0:
            self._jolt(forces.touchdown_jolt, TOUCHDOWN_JOLT_MS)
        self._destroy_finished_one_shots()

    def relax(self) -> None:
        """No simulator data: gentle centring, no vibration."""
        minimum = self._settings.spring.minimum
        self._set_spring(minimum, minimum * self._settings.spring.roll_ratio)
        self._set_vibration(self._stall, "stall", 0.0)
        self._set_vibration(self._taxi, "taxi", 0.0)

    def keep_alive(self) -> None:
        """Restart effects that another program stopped.

        MSFS resets the joystick's force feedback when it starts and when a flight
        loads: our effects stop without any error, and the device's own centring comes
        back. Checked at most once per ``WATCHDOG_INTERVAL_S``.
        """
        now = time.monotonic()
        if now < self._next_check:
            return
        self._next_check = now + WATCHDOG_INTERVAL_S
        effects = (self._spring, self._damper, self._stall, self._taxi)
        stopped = [
            effect
            for effect in effects
            if sdl2.SDL_HapticGetEffectStatus(self._haptic, effect.effect_id) != 1
        ]
        if not stopped:
            return
        LOG.info(
            "%d of %d effects stopped by another program, restarting them",
            len(stopped),
            len(effects),
        )
        self._take_control()
        for effect in stopped:
            self._restart(effect)

    def close(self) -> None:
        """Stop every effect and give the device its own centring back."""
        try:
            sdl2.SDL_HapticStopAll(self._haptic)
            sdl2.SDL_HapticSetAutocenter(self._haptic, 100)
            sdl2.SDL_HapticClose(self._haptic)
            sdl2.SDL_JoystickClose(self._joystick)
        finally:
            sdl2.SDL_Quit()

    def _take_control(self) -> None:
        # The device's own centring would add to ours: qfeel handles centring.
        sdl2.SDL_HapticSetAutocenter(self._haptic, 0)
        sdl2.SDL_HapticSetGain(self._haptic, round(self._settings.device.gain * 100))

    def _start(self, data: sdl2.SDL_HapticEffect) -> _Effect:
        effect_id = sdl2.SDL_HapticNewEffect(self._haptic, ctypes.byref(data))
        if effect_id < 0:
            raise DeviceError(f"cannot create effect: {_sdl_error()}")
        if sdl2.SDL_HapticRunEffect(self._haptic, effect_id, INFINITE) != 0:
            raise DeviceError(f"cannot start effect: {_sdl_error()}")
        return _Effect(effect_id, data)

    def _restart(self, effect: _Effect) -> None:
        # Send the parameters again, then start; if the effect is gone, recreate it.
        sdl2.SDL_HapticUpdateEffect(
            self._haptic, effect.effect_id, ctypes.byref(effect.data)
        )
        if sdl2.SDL_HapticRunEffect(self._haptic, effect.effect_id, INFINITE) != 0:
            sdl2.SDL_HapticDestroyEffect(self._haptic, effect.effect_id)
            effect.effect_id = self._start(effect.data).effect_id

    def _update(self, effect: _Effect) -> None:
        if (
            sdl2.SDL_HapticUpdateEffect(
                self._haptic, effect.effect_id, ctypes.byref(effect.data)
            )
            != 0
        ):
            LOG.warning("effect update refused: %s", _sdl_error())

    def _set_spring(
        self,
        pitch: float,
        roll: float,
        centre_pitch: float = 0.0,
        centre_roll: float = 0.0,
    ) -> None:
        changes = [
            self._sent.changed("spring", pitch, FORCE_STEP),
            self._sent.changed("centre_pitch", centre_pitch, FORCE_STEP),
            self._sent.changed("centre_roll", centre_roll, FORCE_STEP),
        ]
        if any(changes):
            condition = self._spring.data.condition
            _set_condition(condition, roll, pitch)
            # Axis 0 is roll (X, positive right), axis 1 is pitch (Y, positive aft).
            condition.center[0] = _scale_signed(centre_roll)
            condition.center[1] = _scale_signed(centre_pitch)
            self._update(self._spring)

    def _set_vibration(
        self, effect: _Effect, name: str, strength: float, period_ms: int | None = None
    ) -> None:
        changed = self._sent.changed(name, strength, FORCE_STEP)
        periodic = effect.data.periodic
        if period_ms is not None and self._sent.changed(
            f"{name}_period", period_ms, PERIOD_STEP_MS
        ):
            periodic.period = period_ms
            changed = True
        if changed:
            periodic.magnitude = _scale(strength)
            self._update(effect)

    def _jolt(self, strength: float, duration_ms: int) -> None:
        """Single forward push (touchdown)."""
        data = sdl2.SDL_HapticEffect()
        constant = data.constant
        constant.type = sdl2.SDL_HAPTIC_CONSTANT
        _point_along_pitch(constant.direction)
        constant.length = duration_ms
        constant.level = _scale(strength)
        constant.fade_length = duration_ms // 2
        effect_id = sdl2.SDL_HapticNewEffect(self._haptic, ctypes.byref(data))
        if effect_id < 0:
            LOG.warning("touchdown jolt refused: %s", _sdl_error())
            return
        sdl2.SDL_HapticRunEffect(self._haptic, effect_id, 1)
        end = time.monotonic() + duration_ms / 1000 + ONE_SHOT_GRACE_S
        self._one_shots.append((end, effect_id))

    def _destroy_finished_one_shots(self) -> None:
        now = time.monotonic()
        for end, effect_id in self._one_shots:
            if now > end:
                sdl2.SDL_HapticDestroyEffect(self._haptic, effect_id)
        self._one_shots = [(end, i) for end, i in self._one_shots if now <= end]


def _open_joystick(vendor_id: int, product_id: int) -> sdl2.SDL_Joystick:
    first = None
    for index in range(sdl2.SDL_NumJoysticks()):
        joystick = sdl2.SDL_JoystickOpen(index)
        if not joystick or sdl2.SDL_JoystickIsHaptic(joystick) != 1:
            continue
        ids = (
            sdl2.SDL_JoystickGetVendor(joystick),
            sdl2.SDL_JoystickGetProduct(joystick),
        )
        if ids == (vendor_id, product_id):
            LOG.info("joystick: %s", _name(joystick))
            return joystick
        first = first or joystick
    if first:
        LOG.info("preferred joystick not found, using: %s", _name(first))
        return first
    raise DeviceError("no force-feedback joystick connected")


def _condition(kind: int, roll: float, pitch: float) -> sdl2.SDL_HapticEffect:
    data = sdl2.SDL_HapticEffect()
    condition = data.condition
    condition.type = kind
    condition.direction.type = sdl2.SDL_HAPTIC_POLAR
    condition.length = INFINITE
    _set_condition(condition, roll, pitch)
    return data


def _set_condition(
    condition: sdl2.SDL_HapticCondition, roll: float, pitch: float
) -> None:
    # Axis 0 is roll (X), axis 1 is pitch (Y).
    for axis, strength in ((0, roll), (1, pitch)):
        coefficient = _scale(strength)
        condition.right_coeff[axis] = condition.left_coeff[axis] = coefficient
        condition.right_sat[axis] = condition.left_sat[axis] = 0xFFFF
        condition.deadband[axis] = 0
        condition.center[axis] = 0


def _sine(period_ms: int) -> sdl2.SDL_HapticEffect:
    data = sdl2.SDL_HapticEffect()
    periodic = data.periodic
    periodic.type = sdl2.SDL_HAPTIC_SINE
    _point_along_pitch(periodic.direction)
    periodic.length = INFINITE
    periodic.period = period_ms
    periodic.magnitude = 0
    return data


def _point_along_pitch(direction: sdl2.SDL_HapticDirection) -> None:
    direction.type = sdl2.SDL_HAPTIC_CARTESIAN
    direction.dir[0], direction.dir[1] = 0, 1


def _scale(strength: float) -> int:
    return round(clamp(strength) * FULL_SCALE)


def _scale_signed(fraction: float) -> int:
    return round(clamp(fraction, -1.0, 1.0) * FULL_SCALE)


def _name(joystick: sdl2.SDL_Joystick) -> str:
    return sdl2.SDL_JoystickName(joystick).decode(errors="replace")


def _sdl_error() -> str:
    return sdl2.SDL_GetError().decode(errors="replace")
