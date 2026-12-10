# qfeel

*[Version française](README.fr.md)*

Dynamic force feedback for **Microsoft Flight Simulator 2024** on force-feedback
joysticks: the Microsoft SideWinder Force Feedback 2 first, and any DirectInput
force-feedback stick.

MSFS does not drive force-feedback effects. qfeel reads the aircraft state through
SimConnect and turns it into forces you feel in the stick:

- **centring that stiffens with airspeed**, like real controls loaded by dynamic
  pressure (the "q-feel" the project is named after);
- **pitch forces that grow with G** in steep turns and pull-ups;
- a **centre that follows the trim**, so a trimmed aircraft needs no held force;
- light permanent **damping**;
- **stall buffet** when the stall warning sounds;
- **ground rumble** that grows with taxi speed;
- a **touchdown jolt** proportional to the sink rate.

Free and open source (MIT). Windows only, as MSFS.

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and `SimConnect.dll` from the free MSFS SDK
([install guide](https://skitourer.github.io/qfeel/install/)).

```bash
git clone https://github.com/Skitourer/qfeel && cd qfeel
uv sync
uv run qfeel --demo          # feel every effect, MSFS closed
uv run qfeel --init-config   # optional: write the settings file to tune forces
uv run qfeel                 # waits for MSFS, exits when it closes
```

## Documentation

[skitourer.github.io/qfeel](https://skitourer.github.io/qfeel/): install, settings,
how each effect is computed, architecture and decisions, contributing.

## Licence

MIT, see [LICENSE](LICENSE). `SimConnect.dll` belongs to Microsoft and is not
distributed with qfeel.

Developed with the help of Claude (Anthropic).
