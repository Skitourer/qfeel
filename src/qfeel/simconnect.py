"""Minimal ctypes binding to SimConnect.dll: open, request variables, read them, close.

Only the five SimConnect functions qfeel needs (ADR 0002). SimConnect.dll is not
shipped with qfeel: it comes from the MSFS SDK, found by ``find_simconnect_dll``.
Constants and structures come from ``SimConnect.h`` in the MSFS SDK.
"""

import ctypes
import struct
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

DLL_NAME = "SimConnect.dll"
# Location of the DLL inside an MSFS SDK installation.
SDK_DLL_PATH = Path("SimConnect SDK") / "lib" / DLL_NAME
SDK_ENVIRONMENT_VARIABLES = ("MSFS2024_SDK", "MSFS_SDK")

S_OK = 0
# E_FAIL from SimConnect_GetNextDispatch means "no message waiting", not an error.
E_FAIL = -2147467259  # 0x80004005 as a signed HRESULT

RECV_ID_EXCEPTION = 1
RECV_ID_QUIT = 3
RECV_ID_SIMOBJECT_DATA = 8
PERIOD_SIM_FRAME = 3
DATATYPE_FLOAT64 = 4
OBJECT_ID_USER = 0
UNUSED = 0xFFFFFFFF

# SIMCONNECT_RECV: dwSize, dwVersion, dwID.
_HEADER = struct.Struct("<III")
# SIMCONNECT_RECV_EXCEPTION after the header: dwException, dwSendID, dwIndex.
_EXCEPTION = struct.Struct("<III")
# SIMCONNECT_RECV_SIMOBJECT_DATA after the header: dwRequestID, dwObjectID, dwDefineID,
# dwFlags, dwentrynumber, dwoutof, dwDefineCount; the values follow.
_SIMOBJECT_DATA = struct.Struct("<7I")
_DATA_OFFSET = _HEADER.size + _SIMOBJECT_DATA.size

_DEFINITION_ID = 1
_REQUEST_ID = 1


class SimulatorUnavailable(ConnectionError):
    """The simulator is not running or refused the connection."""


@dataclass(frozen=True, slots=True)
class Variable:
    """A simulation variable and the unit it is read in."""

    name: str
    unit: str


@dataclass(frozen=True, slots=True)
class DataMessage:
    """Values of the requested variables, in request order."""

    request_id: int
    values: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class QuitMessage:
    """The simulator is closing."""


@dataclass(frozen=True, slots=True)
class ExceptionMessage:
    """SimConnect rejected a call (code from SIMCONNECT_EXCEPTION)."""

    code: int
    send_id: int
    index: int


@dataclass(frozen=True, slots=True)
class OtherMessage:
    """A message qfeel does not use."""

    message_id: int


Message = DataMessage | QuitMessage | ExceptionMessage | OtherMessage


def parse_message(buffer: bytes) -> Message:
    """Decode one SIMCONNECT_RECV message."""
    _size, _version, message_id = _HEADER.unpack_from(buffer)
    if message_id == RECV_ID_SIMOBJECT_DATA:
        request_id, *_, count = _SIMOBJECT_DATA.unpack_from(buffer, _HEADER.size)
        values = struct.unpack_from(f"<{count}d", buffer, _DATA_OFFSET)
        return DataMessage(request_id=request_id, values=values)
    if message_id == RECV_ID_QUIT:
        return QuitMessage()
    if message_id == RECV_ID_EXCEPTION:
        code, send_id, index = _EXCEPTION.unpack_from(buffer, _HEADER.size)
        return ExceptionMessage(code=code, send_id=send_id, index=index)
    return OtherMessage(message_id=message_id)


def find_simconnect_dll(
    configured: str, environment: Mapping[str, str], folders: Iterable[Path]
) -> Path | None:
    """Return the SimConnect.dll to load, or None if there is none.

    Order: the path set in the configuration, the MSFS SDK named by an environment
    variable, then ``DLL_NAME`` in each of ``folders``.
    """
    if configured:
        path = Path(configured)
        return path if path.is_file() else None
    candidates = [
        Path(environment[name]) / SDK_DLL_PATH
        for name in SDK_ENVIRONMENT_VARIABLES
        if environment.get(name)
    ]
    candidates += [folder / DLL_NAME for folder in folders]
    return next((path for path in candidates if path.is_file()), None)


class SimConnect:
    """An open SimConnect session; close it with ``close``."""

    def __init__(self, dll_path: Path, client_name: str = "qfeel") -> None:
        """Connect to the simulator; raise SimulatorUnavailable if it is not running."""
        self._dll = _load(dll_path)
        self._handle = ctypes.c_void_p()
        result = self._dll.SimConnect_Open(
            ctypes.byref(self._handle), client_name.encode(), None, 0, None, 0
        )
        if result != S_OK:
            raise SimulatorUnavailable(
                f"SimConnect_Open failed ({result & 0xFFFFFFFF:#x})"
            )

    def request(self, variables: Iterable[Variable]) -> None:
        """Ask for ``variables`` on the user's aircraft at every simulation frame."""
        for variable in variables:
            self._check(
                self._dll.SimConnect_AddToDataDefinition(
                    self._handle,
                    _DEFINITION_ID,
                    variable.name.encode(),
                    variable.unit.encode(),
                    DATATYPE_FLOAT64,
                    0.0,
                    UNUSED,
                ),
                f"SimConnect_AddToDataDefinition({variable.name})",
            )
        self._check(
            self._dll.SimConnect_RequestDataOnSimObject(
                self._handle,
                _REQUEST_ID,
                _DEFINITION_ID,
                OBJECT_ID_USER,
                PERIOD_SIM_FRAME,
                0,
                0,
                0,
                0,
            ),
            "SimConnect_RequestDataOnSimObject",
        )

    def receive(self) -> list[Message]:
        """Return every message waiting, oldest first."""
        messages: list[Message] = []
        data = ctypes.c_void_p()
        size = ctypes.c_uint32()
        while True:
            result = self._dll.SimConnect_GetNextDispatch(
                self._handle, ctypes.byref(data), ctypes.byref(size)
            )
            if result == E_FAIL:
                return messages
            self._check(result, "SimConnect_GetNextDispatch")
            messages.append(
                parse_message(ctypes.string_at(data.value or 0, size.value))
            )

    def close(self) -> None:
        """End the session; safe to call twice."""
        if self._handle.value:
            self._dll.SimConnect_Close(self._handle)
            self._handle = ctypes.c_void_p()

    @staticmethod
    def _check(result: int, call: str) -> None:
        if result != S_OK:
            raise SimulatorUnavailable(f"{call} failed ({result & 0xFFFFFFFF:#x})")


def _load(dll_path: Path) -> ctypes.CDLL:
    # On 64-bit Windows there is a single calling convention, so CDLL fits.
    dll = ctypes.CDLL(str(dll_path))
    handle, dword, text = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p
    signatures: dict[str, list[type]] = {
        "SimConnect_Open": [
            ctypes.POINTER(handle),
            text,
            handle,
            dword,
            handle,
            dword,
        ],
        "SimConnect_Close": [handle],
        "SimConnect_AddToDataDefinition": [
            handle,
            dword,
            text,
            text,
            ctypes.c_int,
            ctypes.c_float,
            dword,
        ],
        "SimConnect_RequestDataOnSimObject": [
            handle,
            dword,
            dword,
            dword,
            ctypes.c_int,
            dword,
            dword,
            dword,
            dword,
        ],
        "SimConnect_GetNextDispatch": [
            handle,
            ctypes.POINTER(handle),
            ctypes.POINTER(dword),
        ],
    }
    for name, arguments in signatures.items():
        function = getattr(dll, name)
        function.argtypes = arguments
        # HRESULT is a signed 32-bit integer; c_long would raise nothing on failure,
        # unlike ctypes.HRESULT, so E_FAIL ("no message") can be told apart.
        function.restype = ctypes.c_long
    return dll
