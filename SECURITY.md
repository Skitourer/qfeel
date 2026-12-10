# Security policy

Please report vulnerabilities privately through GitHub's
[private vulnerability reporting](https://github.com/Skitourer/qfeel/security/advisories/new),
not in public issues.

Security model:

- qfeel runs locally with the rights of the user who starts it; it opens no network
  port and sends nothing over the network.
- It loads `SimConnect.dll` from the path set in the settings file or from the MSFS
  SDK: only point it to a DLL from Microsoft's SDK.
- It reads its settings file and writes its log file in the user's profile.
