"""Force-feedback joystick driven through DirectInput (ADR 0007).

Hardware adapter: tested by hand with ``qfeel --demo``, not by unit tests.
"""

import ctypes
import logging
import time
from dataclasses import dataclass, field
from typing import Any

from qfeel import directinput
from qfeel.directinput import (
    INFINITE,
    ConstantForce,
    Device,
    DirectInputError,
    Effect,
    EffectSpec,
    Envelope,
    Periodic,
    condition_pair,
    scale,
)
from qfeel.model import Forces
from qfeel.settings import Settings

LOG = logging.getLogger(__name__)

# Effects are checked once per second: often enough to restore them quickly after the
# simulator resets the device, rarely enough to cost nothing.
WATCHDOG_INTERVAL_S = 1.0
TOUCHDOWN_JOLT_MS = 120
# A finished one-shot effect is freed a little after its end.
ONE_SHOT_GRACE_S = 0.5
# Smallest change worth sending to the device (fraction of full force).
FORCE_STEP = 0.01
PERIOD_STEP_MS = 5
# Cartesian directions: Y is pitch, X is roll. A force along (0, 1) pushes the stick
# forward (felt on a SideWinder Force Feedback 2 with the touchdown jolt).
ALONG_PITCH = (0, 1)
MICROSECONDS_PER_MS = 1000


class DeviceError(RuntimeError):
    """No usable force-feedback joystick, or the device refused an effect."""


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
        self._settings = settings
        try:
            self._device = Device(settings.device.vendor_id, settings.device.product_id)
        except DirectInputError as error:
            raise DeviceError(
                f"cannot open force feedback: {error} "
                "(no force-feedback joystick, or another program is using it)"
            ) from error
        if self._device.preferred_found:
            LOG.info("joystick: %s", self._device.name)
        else:
            LOG.info("preferred joystick not found, using: %s", self._device.name)
        self._sent = _Sent()
        self._one_shots: list[tuple[float, Effect]] = []
        self._next_check = 0.0
        try:
            self._take_control()
            self._spring = self._start(
                EffectSpec(directinput.GUID_SPRING, condition_pair())
            )
            self._damper = self._start(
                EffectSpec(directinput.GUID_DAMPER, condition_pair())
            )
            self._stall = self._start(_sine(settings.stall.period_ms))
            self._taxi = self._start(_sine(100))
        except DirectInputError as error:
            self._device.close()
            raise DeviceError(f"cannot start effects: {error}") from error
        damper = settings.damper.strength
        _set_conditions(self._damper, damper, damper)
        self._send(self._damper)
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
        self._free_finished_one_shots()

    def relax(self) -> None:
        """No simulator data: gentle centring, no vibration."""
        minimum = self._settings.spring.minimum
        self._set_spring(minimum, minimum * self._settings.spring.roll_ratio)
        self._set_vibration(self._stall, "stall", 0.0)
        self._set_vibration(self._taxi, "taxi", 0.0)

    def keep_alive(self) -> None:
        """Restore effects that another program stopped.

        MSFS resets the joystick's force feedback when it starts and when a flight
        loads: our effects stop without any error, and the device's own centring comes
        back. Checked at most once per ``WATCHDOG_INTERVAL_S``.
        """
        now = time.monotonic()
        if now < self._next_check:
            return
        self._next_check = now + WATCHDOG_INTERVAL_S
        effects = (self._spring, self._damper, self._stall, self._taxi)
        stopped = [effect for effect in effects if not self._is_playing(effect)]
        if not stopped:
            return
        LOG.info(
            "%d of %d effects stopped by another program, restarting them",
            len(stopped),
            len(effects),
        )
        try:
            self._device.acquire()
            self._take_control()
        except DirectInputError as error:
            LOG.warning("cannot take the joystick back yet: %s", error)
            return
        # Taking control again may stop the other effects too.
        for effect in effects:
            if not self._is_playing(effect):
                self._restore(effect)

    def close(self) -> None:
        """Stop every effect and give the device its own centring back."""
        try:
            for effect in (self._spring, self._damper, self._stall, self._taxi):
                effect.release()
            for _, effect in self._one_shots:
                effect.release()
            self._device.stop_all()
            self._device.set_autocenter(True)
        except DirectInputError as error:
            LOG.warning("joystick not fully released: %s", error)
        finally:
            self._device.close()

    def _take_control(self) -> None:
        # The device's own centring would add to ours: qfeel handles centring.
        self._device.set_autocenter(False)
        self._device.set_gain(self._settings.device.gain)

    def _start(self, spec: EffectSpec) -> Effect:
        effect = self._device.create_effect(spec)
        effect.start(INFINITE)
        return effect

    def _is_playing(self, effect: Effect) -> bool:
        try:
            return effect.playing()
        except DirectInputError:
            return False

    def _restore(self, effect: Effect) -> None:
        # Send every parameter again and start; if the effect is gone, recreate it in
        # place (same object, so the attributes keep pointing to it).
        try:
            effect.restore()
        except DirectInputError:
            replacement = self._device.create_effect(effect.spec)
            replacement.start(INFINITE)
            effect.take_over(replacement)

    def _send(self, effect: Effect) -> None:
        try:
            effect.update()
        except DirectInputError as error:
            LOG.warning("effect update refused: %s", error)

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
            conditions = _set_conditions(self._spring, roll, pitch)
            # Index 0 is roll (X, positive right), index 1 is pitch (Y, positive aft).
            conditions[0].offset = scale(centre_roll)
            conditions[1].offset = scale(centre_pitch)
            self._send(self._spring)

    def _set_vibration(
        self, effect: Effect, name: str, strength: float, period_ms: int | None = None
    ) -> None:
        changed = self._sent.changed(name, strength, FORCE_STEP)
        periodic: Periodic = effect.spec.type_specific
        if period_ms is not None and self._sent.changed(
            f"{name}_period", period_ms, PERIOD_STEP_MS
        ):
            periodic.period = period_ms * MICROSECONDS_PER_MS
            changed = True
        if changed:
            periodic.magnitude = scale(strength)
            self._send(effect)

    def _jolt(self, strength: float, duration_ms: int) -> None:
        """Single forward push (touchdown)."""
        duration_us = duration_ms * MICROSECONDS_PER_MS
        level = scale(strength)
        # No attack; fades to nothing over the second half of the push.
        envelope = Envelope(
            size=ctypes.sizeof(Envelope),
            attack_level=level,
            attack_time=0,
            fade_level=0,
            fade_time=duration_us // 2,
        )
        spec = EffectSpec(
            directinput.GUID_CONSTANT_FORCE,
            ConstantForce(level),
            direction=ALONG_PITCH,
            duration_us=duration_us,
            envelope=envelope,
        )
        try:
            effect = self._device.create_effect(spec)
            effect.start()
        except DirectInputError as error:
            LOG.warning("touchdown jolt refused: %s", error)
            return
        end = time.monotonic() + duration_ms / 1000 + ONE_SHOT_GRACE_S
        self._one_shots.append((end, effect))

    def _free_finished_one_shots(self) -> None:
        now = time.monotonic()
        for end, effect in self._one_shots:
            if now > end:
                effect.release()
        self._one_shots = [(end, e) for end, e in self._one_shots if now <= end]


def _set_conditions(effect: Effect, roll: float, pitch: float) -> Any:
    """Set both axes' coefficients of a condition effect; return its conditions."""
    conditions = effect.spec.type_specific
    for condition, strength in zip(conditions, (roll, pitch), strict=True):
        coefficient = scale(strength)
        condition.positive_coefficient = condition.negative_coefficient = coefficient
    return conditions


def _sine(period_ms: int) -> EffectSpec:
    return EffectSpec(
        directinput.GUID_SINE,
        Periodic(
            magnitude=0, offset=0, phase=0, period=period_ms * MICROSECONDS_PER_MS
        ),
        direction=ALONG_PITCH,
    )
