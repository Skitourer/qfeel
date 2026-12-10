# qfeel

Dynamic force feedback for **Microsoft Flight Simulator 2024** on force-feedback
joysticks: the Microsoft SideWinder Force Feedback 2 first, and any DirectInput
force-feedback stick.

MSFS reads force-feedback joysticks as plain joysticks and plays no effect on them.
qfeel runs next to the simulator, reads the state of your aircraft through SimConnect
and plays forces in the stick:

| Effect | When | Grows with |
|---|---|---|
| Centring (spring) | always | indicated airspeed squared (dynamic pressure) |
| G stiffening | in flight | load factor |
| Trimmed centre | always | elevator and aileron trim |
| Damping | always | constant |
| Stall buffet | stall warning on, in flight | constant |
| Taxi rumble | on the ground, moving | ground speed |
| Touchdown jolt | at touchdown | sink rate |

- [Install](install.md), then feel every effect with `qfeel --demo`.
- [Settings](configuration.md): tune each force in a text file.
- [Effects](effects.md): how each force is computed.
- [Architecture](architecture.md) and [decisions](adr/index.md) for contributors.

qfeel is free and open source (MIT) and is developed with the help of Claude
(Anthropic).
