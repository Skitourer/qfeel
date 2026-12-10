# Architecture

```mermaid
flowchart LR
    MSFS[MSFS 2024] -- SimConnect.dll --> SC[simconnect.py]
    SC --> T[telemetry.py]
    T -- AircraftState --> M[model.py]
    S[settings.py<br/>config.toml] --> M
    M -- Forces --> J[joystick.py]
    J --> DI[directinput.py]
    DI -- DirectInput --> STICK[Joystick]
    CLI[cli.py] -. loops .-> SC & M & J
    D[demo.py] -- AircraftState --> M
```

| Module | Role | Tests |
|---|---|---|
| `model.py` | aircraft state → forces | unit (pure) |
| `settings.py` | load and validate `config.toml` | unit (pure) |
| `telemetry.py` | variables read and their conversion | unit (pure) |
| `simconnect.py` | ctypes binding, message parser, DLL lookup | unit (parser, lookup) |
| `demo.py` | demo flight scenario | unit |
| `joystick.py` | effects and watchdog | by hand (`qfeel --demo`) |
| `directinput.py` | ctypes binding to DirectInput force feedback | unit (conversions, layouts); device by hand |
| `logfiles.py` | log file names, debug log rotation | unit (pure) |
| `cli.py` | command line, loops over devices and simulator | by hand (real flight) |

The rules live in the pure modules; the adapters only move data between the
simulator, the model and the device.

## Main loop

1. Open the joystick, take control of its centring, start the permanent effects.
2. Find `SimConnect.dll`, connect (retry every 5 s), request the variables.
3. Each update: read waiting messages, compute forces from the latest state, send
   what changed, check the effects still run (watchdog).
4. On the simulator's quit message: stop the effects, give the stick its own centring
   back and exit.
