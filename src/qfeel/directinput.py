"""Minimal ctypes binding to DirectInput 8 force feedback (ADR 0007).

Only what qfeel needs: find a force-feedback game controller, take it, play condition
(spring, damper), periodic (sine) and constant-force effects, and change their
parameters without restarting them. Constants, GUIDs, structures and COM method
indexes come from ``dinput.h`` in the Windows SDK.

The device calls are a hardware adapter, tested by hand (``qfeel --demo``); the
conversions are pure and unit-tested.
"""

import contextlib
import ctypes
import uuid
from collections.abc import Callable, Sequence
from ctypes import wintypes
from dataclasses import dataclass, field
from typing import Any

# DirectInput values: forces and coefficients from -10000 to 10000, times in
# microseconds.
NOMINAL_MAX = 10000
INFINITE = 0xFFFFFFFF
NO_TRIGGER = 0xFFFFFFFF
DIRECTINPUT_VERSION = 0x0800
CLASS_GAME_CONTROLLER = 4
ENUM_ATTACHED_ONLY = 0x1
ENUM_FORCE_FEEDBACK = 0x100
ENUM_STOP = 0
AXIS_ANY_INSTANCE = 0x3 | 0x00FFFF00  # DIDFT_AXIS | DIDFT_ANYINSTANCE
DATA_FORMAT_ABSOLUTE_AXES = 0x1
COOPERATIVE_EXCLUSIVE_BACKGROUND = 0x1 | 0x8
EFFECT_CARTESIAN_OFFSETS = 0x10 | 0x2  # DIEFF_CARTESIAN | DIEFF_OBJECTOFFSETS
PARAMETERS_ALL = 0x3FF  # DIEP_ALLPARAMS: everything, used to create or restore
PARAMETERS_TYPE_SPECIFIC = 0x100
# Change parameters without stopping and restarting the effect.
PARAMETERS_NO_RESTART = 0x40000000
STATUS_PLAYING = 0x1
E_POINTER = -2147467261  # 0x80004003
COMMAND_STOP_ALL = 0x2
PROPERTY_GAIN = 7
PROPERTY_AUTOCENTER = 9
PROPERTY_HOW_DEVICE = 0
# Axis offsets in qfeel's data format (two LONGs: X then Y).
ROLL_AXIS_OFFSET = 0
PITCH_AXIS_OFFSET = 4

# COM method indexes in the vtables (dinput.h declaration order).
_RELEASE = 2
_INPUT_CREATE_DEVICE = 3
_INPUT_ENUM_DEVICES = 4
_DEVICE_SET_PROPERTY = 6
_DEVICE_ACQUIRE = 7
_DEVICE_UNACQUIRE = 8
_DEVICE_SET_DATA_FORMAT = 11
_DEVICE_SET_COOPERATIVE_LEVEL = 13
_DEVICE_CREATE_EFFECT = 18
_DEVICE_SEND_FORCE_FEEDBACK_COMMAND = 22
_EFFECT_SET_PARAMETERS = 6
_EFFECT_START = 7
_EFFECT_STOP = 8
_EFFECT_GET_STATUS = 9


class DirectInputError(OSError):
    """A DirectInput call failed; ``code`` is its HRESULT."""

    def __init__(self, call: str, code: int) -> None:
        """Describe the failed ``call`` and its HRESULT ``code``."""
        super().__init__(f"{call} failed: 0x{code & 0xFFFFFFFF:08X}")
        self.code = code


class Guid(ctypes.Structure):
    """Windows GUID."""

    _fields_ = (
        ("data1", wintypes.DWORD),
        ("data2", wintypes.WORD),
        ("data3", wintypes.WORD),
        ("data4", ctypes.c_ubyte * 8),
    )


def guid(text: str) -> Guid:
    """GUID from its usual text form."""
    value = Guid()
    ctypes.memmove(ctypes.byref(value), uuid.UUID(text).bytes_le, ctypes.sizeof(Guid))
    return value


def vendor_and_product(product_guid: Guid) -> tuple[int, int]:
    """USB vendor and product ids of a DirectInput product GUID (low and high words)."""
    data1 = int(product_guid.data1)
    return data1 & 0xFFFF, data1 >> 16


def scale(fraction: float) -> int:
    """DirectInput value for a fraction from -1 to 1."""
    return round(max(-1.0, min(1.0, fraction)) * NOMINAL_MAX)


IID_DIRECT_INPUT_8W = guid("BF798031-483A-4DA2-AA99-5D64ED369700")
GUID_X_AXIS = guid("A36D02E0-C9F3-11CF-BFC7-444553540000")
GUID_Y_AXIS = guid("A36D02E1-C9F3-11CF-BFC7-444553540000")
GUID_CONSTANT_FORCE = guid("13541C20-8E33-11D0-9AD0-00A0C9A06E35")
GUID_SINE = guid("13541C23-8E33-11D0-9AD0-00A0C9A06E35")
GUID_SPRING = guid("13541C27-8E33-11D0-9AD0-00A0C9A06E35")
GUID_DAMPER = guid("13541C28-8E33-11D0-9AD0-00A0C9A06E35")


class ObjectDataFormat(ctypes.Structure):
    """DIOBJECTDATAFORMAT."""

    _fields_ = (
        ("guid", ctypes.POINTER(Guid)),
        ("offset", wintypes.DWORD),
        ("type", wintypes.DWORD),
        ("flags", wintypes.DWORD),
    )


class DataFormat(ctypes.Structure):
    """DIDATAFORMAT."""

    _fields_ = (
        ("size", wintypes.DWORD),
        ("object_size", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("data_size", wintypes.DWORD),
        ("object_count", wintypes.DWORD),
        ("objects", ctypes.POINTER(ObjectDataFormat)),
    )


class DeviceInstance(ctypes.Structure):
    """DIDEVICEINSTANCEW."""

    _fields_ = (
        ("size", wintypes.DWORD),
        ("instance_guid", Guid),
        ("product_guid", Guid),
        ("device_type", wintypes.DWORD),
        ("instance_name", wintypes.WCHAR * 260),
        ("product_name", wintypes.WCHAR * 260),
        ("force_feedback_driver_guid", Guid),
        ("usage_page", wintypes.WORD),
        ("usage", wintypes.WORD),
    )


class Envelope(ctypes.Structure):
    """DIENVELOPE: levels 0 to 10000, times in microseconds."""

    _fields_ = (
        ("size", wintypes.DWORD),
        ("attack_level", wintypes.DWORD),
        ("attack_time", wintypes.DWORD),
        ("fade_level", wintypes.DWORD),
        ("fade_time", wintypes.DWORD),
    )


class EffectParameters(ctypes.Structure):
    """DIEFFECT."""

    _fields_ = (
        ("size", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("duration", wintypes.DWORD),
        ("sample_period", wintypes.DWORD),
        ("gain", wintypes.DWORD),
        ("trigger_button", wintypes.DWORD),
        ("trigger_repeat_interval", wintypes.DWORD),
        ("axis_count", wintypes.DWORD),
        ("axes", ctypes.POINTER(wintypes.DWORD)),
        ("directions", ctypes.POINTER(wintypes.LONG)),
        ("envelope", ctypes.POINTER(Envelope)),
        ("type_specific_size", wintypes.DWORD),
        ("type_specific", ctypes.c_void_p),
        ("start_delay", wintypes.DWORD),
    )


class ConstantForce(ctypes.Structure):
    """DICONSTANTFORCE."""

    _fields_ = (("magnitude", wintypes.LONG),)


class Periodic(ctypes.Structure):
    """DIPERIODIC: period in microseconds."""

    _fields_ = (
        ("magnitude", wintypes.DWORD),
        ("offset", wintypes.LONG),
        ("phase", wintypes.DWORD),
        ("period", wintypes.DWORD),
    )


class Condition(ctypes.Structure):
    """DICONDITION, one per axis."""

    _fields_ = (
        ("offset", wintypes.LONG),
        ("positive_coefficient", wintypes.LONG),
        ("negative_coefficient", wintypes.LONG),
        ("positive_saturation", wintypes.DWORD),
        ("negative_saturation", wintypes.DWORD),
        ("dead_band", wintypes.LONG),
    )


class PropertyDword(ctypes.Structure):
    """DIPROPDWORD: header (size, header size, object, how) and value."""

    _fields_ = (
        ("size", wintypes.DWORD),
        ("header_size", wintypes.DWORD),
        ("object", wintypes.DWORD),
        ("how", wintypes.DWORD),
        ("value", wintypes.DWORD),
    )


def condition_pair() -> Any:
    """Two DICONDITION, roll (X) then pitch (Y), full saturation, no dead band."""
    conditions: Any = (Condition * 2)()
    for condition in conditions:
        condition.positive_saturation = condition.negative_saturation = NOMINAL_MAX
    return conditions


_AXES: Any = (wintypes.DWORD * 2)(ROLL_AXIS_OFFSET, PITCH_AXIS_OFFSET)


@dataclass
class EffectSpec:
    """What an effect is: its kind, direction, duration and parameter structures."""

    kind: Guid
    type_specific: Any
    direction: tuple[int, int] = (0, 1)
    duration_us: int = INFINITE
    envelope: Envelope | None = None
    _directions: Any = field(default=None, init=False, repr=False)

    def parameters(self) -> EffectParameters:
        """The DIEFFECT structure; it points into this spec, which must stay alive."""
        self._directions: Any = (wintypes.LONG * 2)(*self.direction)
        envelope = ctypes.pointer(self.envelope) if self.envelope is not None else None
        return EffectParameters(
            ctypes.sizeof(EffectParameters),
            EFFECT_CARTESIAN_OFFSETS,
            self.duration_us,
            0,
            NOMINAL_MAX,
            NO_TRIGGER,
            0,
            2,
            _AXES,
            self._directions,
            envelope,
            ctypes.sizeof(self.type_specific),
            ctypes.cast(ctypes.byref(self.type_specific), ctypes.c_void_p),
            0,
        )


def _method(
    interface: ctypes.c_void_p, index: int, name: str, *argument_types: Any
) -> Callable[..., int]:
    """Call COM method ``index`` of ``interface``; raise on a failed HRESULT."""
    if not interface:
        raise DirectInputError(f"{name} (object released)", E_POINTER)
    vtable = ctypes.cast(
        interface, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
    ).contents
    prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argument_types)
    function = prototype(vtable[index])

    def call(*arguments: Any) -> int:
        result = int(function(interface, *arguments))
        if result < 0:
            raise DirectInputError(name, result)
        return result

    return call


def _release(interface: ctypes.c_void_p) -> None:
    if interface:
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(
            ctypes.cast(
                interface, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
            ).contents[_RELEASE]
        )(interface)


class Effect:
    """A DirectInput effect created on the device."""

    def __init__(self, interface: ctypes.c_void_p, spec: EffectSpec) -> None:
        """Wrap an effect ``interface`` created from ``spec``."""
        self._interface = interface
        self.spec = spec
        self._parameters = spec.parameters()

    def start(self, iterations: int = 1) -> None:
        """Play the effect (``iterations`` times; INFINITE effects last until stopped)."""
        _method(
            self._interface, _EFFECT_START, "Start", wintypes.DWORD, wintypes.DWORD
        )(iterations, 0)

    def update(self) -> None:
        """Send the spec's changed type-specific parameters, without a restart."""
        self._set_parameters(PARAMETERS_TYPE_SPECIFIC | PARAMETERS_NO_RESTART)

    def restore(self) -> None:
        """Send every parameter again and start, after another program reset the device."""
        self._set_parameters(PARAMETERS_ALL)
        self.start()

    def playing(self) -> bool:
        """Whether the device is playing the effect."""
        status = wintypes.DWORD()
        _method(
            self._interface,
            _EFFECT_GET_STATUS,
            "GetEffectStatus",
            ctypes.POINTER(wintypes.DWORD),
        )(ctypes.byref(status))
        return bool(status.value & STATUS_PLAYING)

    def take_over(self, replacement: "Effect") -> None:
        """Become ``replacement`` (a new effect with the same spec), so references stay valid."""
        _release(self._interface)
        self._interface = replacement._interface
        self._parameters = replacement._parameters
        replacement._interface = ctypes.c_void_p()

    def release(self) -> None:
        """Stop and free the effect."""
        # Already stopped, or the device was reset: releasing is enough.
        with contextlib.suppress(DirectInputError):
            _method(self._interface, _EFFECT_STOP, "Stop")()
        _release(self._interface)
        self._interface = ctypes.c_void_p()

    def _set_parameters(self, flags: int) -> None:
        _method(
            self._interface,
            _EFFECT_SET_PARAMETERS,
            "SetParameters",
            ctypes.POINTER(EffectParameters),
            wintypes.DWORD,
        )(ctypes.byref(self._parameters), flags)


class Device:
    """A force-feedback game controller taken exclusively by qfeel."""

    def __init__(self, vendor_id: int, product_id: int) -> None:
        """Open the controller with these USB ids, or else the first force-feedback one."""
        self._dinput8 = ctypes.WinDLL("dinput8")
        self._user32 = ctypes.WinDLL("user32")
        self._direct_input = ctypes.c_void_p()
        self._interface = ctypes.c_void_p()
        self._create_direct_input()
        instances = self._force_feedback_controllers()
        if not instances:
            raise DirectInputError("EnumDevices (no force-feedback joystick)", 0)
        preferred = [
            instance
            for instance in instances
            if vendor_and_product(instance.product_guid) == (vendor_id, product_id)
        ]
        self.preferred_found = bool(preferred)
        chosen = (preferred or instances)[0]
        self.name = str(chosen.product_name)
        _method(
            self._direct_input,
            _INPUT_CREATE_DEVICE,
            "CreateDevice",
            ctypes.POINTER(Guid),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
        )(ctypes.byref(chosen.instance_guid), ctypes.byref(self._interface), None)
        self._set_data_format()
        self._set_cooperative_level()
        self.acquire()

    def acquire(self) -> None:
        """Take the device (again, after another program took it)."""
        _method(self._interface, _DEVICE_ACQUIRE, "Acquire")()

    def set_autocenter(self, enabled: bool) -> None:
        """Turn the device's own centring spring on or off.

        DirectInput only accepts it while the device is not acquired: the device is
        released for the change, which may stop the effects playing.
        """
        with contextlib.suppress(DirectInputError):
            _method(self._interface, _DEVICE_UNACQUIRE, "Unacquire")()
        self._set_property(PROPERTY_AUTOCENTER, int(enabled))
        self.acquire()

    def set_gain(self, fraction: float) -> None:
        """Overall gain of every effect, from 0 to 1."""
        self._set_property(PROPERTY_GAIN, scale(fraction))

    def create_effect(self, spec: EffectSpec) -> Effect:
        """Create the effect described by ``spec`` (not started)."""
        interface = ctypes.c_void_p()
        parameters = spec.parameters()
        _method(
            self._interface,
            _DEVICE_CREATE_EFFECT,
            "CreateEffect",
            ctypes.POINTER(Guid),
            ctypes.POINTER(EffectParameters),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
        )(
            ctypes.byref(spec.kind),
            ctypes.byref(parameters),
            ctypes.byref(interface),
            None,
        )
        return Effect(interface, spec)

    def stop_all(self) -> None:
        """Stop every effect on the device."""
        _method(
            self._interface,
            _DEVICE_SEND_FORCE_FEEDBACK_COMMAND,
            "SendForceFeedbackCommand",
            wintypes.DWORD,
        )(COMMAND_STOP_ALL)

    def close(self) -> None:
        """Give the device back to Windows and free DirectInput."""
        try:
            _method(self._interface, _DEVICE_UNACQUIRE, "Unacquire")()
        finally:
            _release(self._interface)
            _release(self._direct_input)
            if self._window:
                self._user32.DestroyWindow(self._window)

    def _create_direct_input(self) -> None:
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE
        kernel32.GetModuleHandleW.argtypes = (wintypes.LPCWSTR,)
        create = self._dinput8.DirectInput8Create
        create.restype = ctypes.c_long
        create.argtypes = (
            wintypes.HINSTANCE,
            wintypes.DWORD,
            ctypes.POINTER(Guid),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
        )
        result = int(
            create(
                kernel32.GetModuleHandleW(None),
                DIRECTINPUT_VERSION,
                ctypes.byref(IID_DIRECT_INPUT_8W),
                ctypes.byref(self._direct_input),
                None,
            )
        )
        if result < 0:
            raise DirectInputError("DirectInput8Create", result)

    def _force_feedback_controllers(self) -> Sequence[DeviceInstance]:
        found: list[DeviceInstance] = []
        callback_type = ctypes.WINFUNCTYPE(
            wintypes.BOOL, ctypes.POINTER(DeviceInstance), ctypes.c_void_p
        )

        def on_device(instance: Any, _context: Any) -> int:
            copy = DeviceInstance()
            ctypes.memmove(ctypes.byref(copy), instance, ctypes.sizeof(DeviceInstance))
            found.append(copy)
            return 1  # DIENUM_CONTINUE: list them all to find the preferred one

        callback = callback_type(on_device)
        _method(
            self._direct_input,
            _INPUT_ENUM_DEVICES,
            "EnumDevices",
            wintypes.DWORD,
            callback_type,
            ctypes.c_void_p,
            wintypes.DWORD,
        )(
            CLASS_GAME_CONTROLLER,
            callback,
            None,
            ENUM_ATTACHED_ONLY | ENUM_FORCE_FEEDBACK,
        )
        return found

    def _set_data_format(self) -> None:
        # Effects name their axes by offset in a data format: X (roll) then Y (pitch).
        self._objects: Any = (ObjectDataFormat * 2)(
            ObjectDataFormat(
                ctypes.pointer(GUID_X_AXIS), ROLL_AXIS_OFFSET, AXIS_ANY_INSTANCE, 0
            ),
            ObjectDataFormat(
                ctypes.pointer(GUID_Y_AXIS), PITCH_AXIS_OFFSET, AXIS_ANY_INSTANCE, 0
            ),
        )
        self._data_format = DataFormat(
            ctypes.sizeof(DataFormat),
            ctypes.sizeof(ObjectDataFormat),
            DATA_FORMAT_ABSOLUTE_AXES,
            8,
            2,
            self._objects,
        )
        _method(
            self._interface,
            _DEVICE_SET_DATA_FORMAT,
            "SetDataFormat",
            ctypes.POINTER(DataFormat),
        )(ctypes.byref(self._data_format))

    def _set_cooperative_level(self) -> None:
        # Force feedback needs exclusive access, tied to a window of this process: a
        # hidden one, so that it works with qfeelw (no console) too.
        create_window = self._user32.CreateWindowExW
        create_window.restype = wintypes.HWND
        create_window.argtypes = (
            wintypes.DWORD,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.DWORD,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.HWND,
            wintypes.HMENU,
            wintypes.HINSTANCE,
            wintypes.LPVOID,
        )
        self._window = create_window(
            0, "STATIC", "qfeel", 0, 0, 0, 0, 0, None, None, None, None
        )
        _method(
            self._interface,
            _DEVICE_SET_COOPERATIVE_LEVEL,
            "SetCooperativeLevel",
            wintypes.HWND,
            wintypes.DWORD,
        )(self._window, COOPERATIVE_EXCLUSIVE_BACKGROUND)

    def _set_property(self, property_id: int, value: int) -> None:
        data = PropertyDword(
            ctypes.sizeof(PropertyDword), 16, 0, PROPERTY_HOW_DEVICE, value
        )
        _method(
            self._interface,
            _DEVICE_SET_PROPERTY,
            "SetProperty",
            ctypes.c_void_p,
            ctypes.POINTER(PropertyDword),
        )(property_id, ctypes.byref(data))
