import ctypes

import pytest

from qfeel import directinput
from qfeel.directinput import (
    EFFECT_CARTESIAN_OFFSETS,
    INFINITE,
    NOMINAL_MAX,
    ConstantForce,
    EffectSpec,
    Guid,
    condition_pair,
    guid,
    scale,
    vendor_and_product,
)


def test_guid_text_becomes_windows_layout() -> None:
    value = guid("13541C20-8E33-11D0-9AD0-00A0C9A06E35")
    assert value.data1 == 0x13541C20
    assert value.data2 == 0x8E33
    assert value.data3 == 0x11D0
    assert bytes(value.data4) == bytes.fromhex("9AD000A0C9A06E35")


def test_product_guid_holds_vendor_and_product_ids() -> None:
    # DirectInput product GUIDs start with MAKELONG(vendor id, product id).
    sidewinder = guid("001B045E-0000-0000-0000-504944564944")
    assert vendor_and_product(sidewinder) == (0x045E, 0x001B)


def test_scale_maps_fractions_to_directinput_range() -> None:
    assert scale(0.0) == 0
    assert scale(0.5) == NOMINAL_MAX // 2
    assert scale(-1.0) == -NOMINAL_MAX
    assert scale(3.0) == NOMINAL_MAX


@pytest.mark.parametrize(
    ("structure", "size_64_bit"),
    [
        (Guid, 16),
        (directinput.ObjectDataFormat, 24),
        (directinput.DataFormat, 32),
        (directinput.DeviceInstance, 1100),
        (directinput.Envelope, 20),
        (directinput.EffectParameters, 80),
        (directinput.ConstantForce, 4),
        (directinput.Periodic, 16),
        (directinput.Condition, 24),
        (directinput.PropertyDword, 20),
    ],
)
def test_structures_match_the_windows_layout(
    structure: type[ctypes.Structure], size_64_bit: int
) -> None:
    # Sizes of the dinput.h structures in a 64-bit process.
    assert ctypes.sizeof(structure) == size_64_bit


def test_effect_parameters_describe_two_axes_and_the_type_specific_data() -> None:
    force = ConstantForce(1234)
    spec = EffectSpec(directinput.GUID_CONSTANT_FORCE, force, direction=(0, 1))
    parameters = spec.parameters()
    assert parameters.size == ctypes.sizeof(directinput.EffectParameters)
    assert parameters.flags == EFFECT_CARTESIAN_OFFSETS
    assert parameters.duration == INFINITE
    assert parameters.axis_count == 2
    assert [parameters.axes[0], parameters.axes[1]] == [0, 4]
    assert [parameters.directions[0], parameters.directions[1]] == [0, 1]
    assert not parameters.envelope
    assert parameters.type_specific_size == ctypes.sizeof(ConstantForce)
    assert parameters.type_specific == ctypes.addressof(force)


def test_conditions_start_without_force_and_with_full_saturation() -> None:
    conditions = condition_pair()
    assert len(conditions) == 2
    for condition in conditions:
        assert condition.positive_coefficient == condition.negative_coefficient == 0
        assert condition.positive_saturation == NOMINAL_MAX
        assert condition.dead_band == 0


class FakeComObject:
    """A COM object whose methods record their calls and return S_OK."""

    def __init__(
        self, method_count: int, results: dict[int, int] | None = None
    ) -> None:
        """Build a vtable of ``method_count`` recording methods."""
        self.calls: list[tuple[int, tuple[object, ...]]] = []
        self.results = results or {}
        prototype = ctypes.WINFUNCTYPE(
            ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
        )
        self._callbacks = [
            prototype(self._recorder(index)) for index in range(method_count)
        ]
        self._vtable = (ctypes.c_void_p * method_count)(
            *[ctypes.cast(callback, ctypes.c_void_p) for callback in self._callbacks]
        )
        self._object = ctypes.pointer(ctypes.pointer(self._vtable))
        self.pointer = ctypes.cast(self._object, ctypes.c_void_p)

    def _recorder(self, index: int):
        def record(_this: int, first: int | None, second: int | None) -> int:
            self.calls.append((index, (first, second)))
            return self.results.get(index, 0)

        return record

    def called(self) -> list[int]:
        return [index for index, _ in self.calls]


def make_effect(fake: FakeComObject) -> directinput.Effect:
    spec = EffectSpec(directinput.GUID_CONSTANT_FORCE, ConstantForce(0))
    return directinput.Effect(fake.pointer, spec)


def test_update_changes_only_the_force_without_restart() -> None:
    fake = FakeComObject(13)
    make_effect(fake).update()
    index, (_, flags) = fake.calls[0]
    assert index == 6  # SetParameters
    assert (
        flags
        == directinput.PARAMETERS_TYPE_SPECIFIC | directinput.PARAMETERS_NO_RESTART
    )


def test_restore_sends_everything_then_starts() -> None:
    fake = FakeComObject(13)
    make_effect(fake).restore()
    assert fake.called() == [6, 7]
    assert fake.calls[0][1][1] == directinput.PARAMETERS_ALL


def test_failed_call_raises_with_its_code() -> None:
    fake = FakeComObject(13, results={7: -2147024809})  # E_INVALIDARG
    with pytest.raises(directinput.DirectInputError, match="Start failed: 0x80070057"):
        make_effect(fake).start()


def test_released_effect_refuses_calls() -> None:
    fake = FakeComObject(13)
    effect = make_effect(fake)
    effect.release()
    assert fake.called() == [8, 2]  # Stop, Release
    with pytest.raises(directinput.DirectInputError, match="released"):
        effect.update()


def test_take_over_keeps_the_object_and_uses_the_new_effect() -> None:
    old, new = FakeComObject(13), FakeComObject(13)
    effect = make_effect(old)
    effect.take_over(make_effect(new))
    effect.update()
    assert old.called() == [2]  # the old effect is released
    assert new.called() == [6]


def make_device(fake: FakeComObject) -> directinput.Device:
    device = directinput.Device.__new__(directinput.Device)
    # No real device in tests: the fake stands for the DirectInput device.
    device._interface = fake.pointer  # pyright: ignore[reportPrivateUsage]
    return device


def test_autocentre_is_set_while_the_device_is_released() -> None:
    fake = FakeComObject(32)
    make_device(fake).set_autocenter(False)
    assert fake.called() == [8, 6, 7]  # Unacquire, SetProperty, Acquire


def test_gain_and_stop_all_reach_the_device() -> None:
    fake = FakeComObject(32)
    device = make_device(fake)
    device.set_gain(0.8)
    device.stop_all()
    assert fake.called() == [6, 22]
    assert fake.calls[0][1][0] == directinput.PROPERTY_GAIN
    assert fake.calls[1][1][0] == directinput.COMMAND_STOP_ALL


def test_create_effect_asks_the_device() -> None:
    fake = FakeComObject(32)
    spec = EffectSpec(directinput.GUID_SINE, directinput.Periodic())
    effect = make_device(fake).create_effect(spec)
    assert fake.called() == [18]
    assert effect.spec is spec
