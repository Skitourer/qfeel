import struct
from pathlib import Path

from qfeel.simconnect import (
    DLL_NAME,
    RECV_ID_EXCEPTION,
    RECV_ID_QUIT,
    RECV_ID_SIMOBJECT_DATA,
    SDK_DLL_PATH,
    DataMessage,
    ExceptionMessage,
    OtherMessage,
    QuitMessage,
    find_simconnect_dll,
    parse_message,
)


def header(message_id: int, size: int) -> bytes:
    return struct.pack("<III", size, 1, message_id)


def test_parses_simobject_data() -> None:
    values = (120.5, 0.0, 118.0, 1.0, -350.0)
    body = struct.pack("<7I", 7, 0, 1, 0, 1, 1, len(values))
    payload = struct.pack(f"<{len(values)}d", *values)
    size = 12 + len(body) + len(payload)
    message = parse_message(header(RECV_ID_SIMOBJECT_DATA, size) + body + payload)
    assert message == DataMessage(request_id=7, values=values)


def test_parses_quit() -> None:
    assert parse_message(header(RECV_ID_QUIT, 12)) == QuitMessage()


def test_parses_exception() -> None:
    message = parse_message(
        header(RECV_ID_EXCEPTION, 24) + struct.pack("<III", 7, 3, 2)
    )
    assert message == ExceptionMessage(code=7, send_id=3, index=2)


def test_other_messages_keep_their_id() -> None:
    assert parse_message(header(2, 12)) == OtherMessage(message_id=2)


def make_dll(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / DLL_NAME
    path.write_bytes(b"")
    return path


def test_configured_path_wins(tmp_path: Path) -> None:
    configured = make_dll(tmp_path / "custom")
    make_dll(tmp_path / "here")
    found = find_simconnect_dll(str(configured), {}, [tmp_path / "here"])
    assert found == configured


def test_missing_configured_path_finds_nothing(tmp_path: Path) -> None:
    make_dll(tmp_path)
    assert find_simconnect_dll(str(tmp_path / "nope.dll"), {}, [tmp_path]) is None


def test_sdk_is_searched_before_folders(tmp_path: Path) -> None:
    sdk = tmp_path / "sdk"
    expected = make_dll(sdk / SDK_DLL_PATH.parent)
    make_dll(tmp_path / "here")
    found = find_simconnect_dll("", {"MSFS_SDK": str(sdk)}, [tmp_path / "here"])
    assert found == expected


def test_folders_are_searched_in_order(tmp_path: Path) -> None:
    expected = make_dll(tmp_path / "second")
    found = find_simconnect_dll(
        "", {"MSFS2024_SDK": ""}, [tmp_path / "first", tmp_path / "second"]
    )
    assert found == expected


def test_nothing_found(tmp_path: Path) -> None:
    assert find_simconnect_dll("", {}, [tmp_path]) is None
