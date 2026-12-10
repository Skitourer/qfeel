# ADR 0002 – Own SimConnect binding, SimConnect.dll not shipped

- Status: accepted (2026-12)
- Context: the Python `SimConnect` package is AGPL-3.0, which would extend to qfeel
  (MIT), above all inside a packaged executable. qfeel uses five SimConnect functions.
  `SimConnect.dll` belongs to Microsoft and its redistribution by third parties is not
  clearly allowed (open questions without official answer on the MSFS developer forum).
- Decision: `simconnect.py`, a ctypes binding to the five functions, with a pure
  message parser; the DLL comes from the user's MSFS SDK, found through the settings,
  `MSFS2024_SDK`/`MSFS_SDK`, then known folders. It is git-ignored and never shipped.
- Consequences: qfeel stays MIT with no copyleft dependency; users install the free
  SDK once; the binding mirrors what the Rust port will need.
- Rejected: the AGPL package (licence); relicensing qfeel to AGPL (the user chose MIT);
  bundling the DLL (no written permission from Microsoft).
